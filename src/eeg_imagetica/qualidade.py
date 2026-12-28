"""Avalia a qualidade das gravações e decide quais entram na análise.

Uso, com o ambiente virtual ativado e depois do catálogo:

    python -m eeg_imagetica.qualidade

- data/qualidade/problemas.parquet: uma linha por problema, com o valor e o limite;
- data/qualidade/decisoes.parquet: uma linha por gravação, "incluir" ou "excluir";
- reports/qualidade.md: resumo para leitura, montado em relatorio.py.

Os limites ficam em config.py. Nenhum dado original é alterado.
"""

import argparse
import sys
from collections.abc import Iterator
from itertools import zip_longest
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from eeg_imagetica import config
from eeg_imagetica.catalogo import (
    ErroCatalogo,
    abrir_edf,
    descrever_gravacao,
    encontrar_arquivos,
    salvar_tabelas,
)
from eeg_imagetica.relatorio import descrever_problema, salvar_relatorio

# O efeito de cada problema.
AVISO = "aviso"
DESCARTA = "descarta o evento"
EXCLUI = "exclui a gravação"

# Bem menor que o intervalo entre amostras (0,00625 s): só absorve o erro de
# arredondamento do computador ao somar tempos.
TOLERANCIA_S = 1e-6

ESQUEMA_PROBLEMAS = pa.schema(
    {
        "participante": pa.string(),
        "gravacao": pa.string(),
        "tipo": pa.string(),
        "efeito": pa.string(),  # AVISO, DESCARTA ou EXCLUI
        "valor": pa.float64(),
        "limite": pa.float64(),
        # As próximas colunas ficam vazias quando não se aplicam.
        "canal": pa.string(),  # nome do canal ou "todos"
        "evento": pa.int64(),  # coluna "ordem" da tabela de eventos
        "inicio_s": pa.float64(),  # posição na gravação
        "detalhe": pa.string(),
    }
)

ESQUEMA_DECISOES = pa.schema(
    {
        "participante": pa.string(),
        "gravacao": pa.string(),
        "decisao": pa.string(),  # incluir ou excluir
        "motivo": pa.string(),  # vazio quando a gravação é incluída
        "uteis_esquerda": pa.int64(),  # eventos de imaginação não descartados
        "uteis_direita": pa.int64(),
    }
)


class ErroQualidade(Exception):
    """Falha que impede concluir a avaliação."""


def problema(tipo: str, efeito: str, valor: float, limite: float, **local) -> dict:
    """Monta uma linha; "local" pode ter canal, evento, inicio_s e detalhe."""
    return {"tipo": tipo, "efeito": efeito, "valor": valor, "limite": limite} | local


# As funções "avaliar" e "verificar" entregam um resultado por vez, com "yield".


def avaliar_metadados(gravacao: dict, canais: list[str]) -> Iterator[dict]:
    """Confere frequência, canais e duração."""
    frequencia, esperada = gravacao["frequencia_hz"], config.FREQUENCIA_AMOSTRAGEM_HZ
    if frequencia != esperada:
        yield problema("frequencia", EXCLUI, frequencia, esperada)

    # Se um arquivo tiver canais a mais ou a menos, zip_longest completa com None.
    trocados = sum(a != b for a, b in zip_longest(canais, config.CANAIS))
    if trocados:
        total = f"{len(canais)} canais no arquivo"
        yield problema("canais", EXCLUI, trocados, 0, detalhe=total)

    duracao = gravacao["duracao_s"]
    if duracao < config.DURACAO_MINIMA_S:
        yield problema("duracao", AVISO, duracao, config.DURACAO_MINIMA_S)
    if duracao > config.DURACAO_MAXIMA_S:
        yield problema("duracao", AVISO, duracao, config.DURACAO_MAXIMA_S)


def tempo_na_janela(evento: dict, inicio: float, fim: float) -> float:
    """Quantos segundos de um trecho caem na janela de análise do evento."""
    inicio_janela = evento["inicio_s"] + config.JANELA_INICIO_S
    fim_janela = evento["inicio_s"] + config.JANELA_FIM_S
    comum = min(fim, fim_janela) - max(inicio, inicio_janela)
    return comum if comum > TOLERANCIA_S else 0.0


def verificar_janela(
    evento: dict, eventos: list[dict], fim_da_gravacao: float
) -> Iterator[tuple[str, float, float]]:
    """Entrega causa, valor e limite de cada motivo para não usar a janela."""
    if evento["duracao_s"] < config.JANELA_FIM_S - TOLERANCIA_S:
        yield "evento curto", evento["duracao_s"], config.JANELA_FIM_S
    fim_da_janela = evento["inicio_s"] + config.JANELA_FIM_S
    if fim_da_janela > fim_da_gravacao + TOLERANCIA_S:
        yield "passa do fim da gravação", fim_da_janela, fim_da_gravacao
    for outro in eventos:
        fim = outro["inicio_s"] + outro["duracao_s"]
        comum = tempo_na_janela(evento, outro["inicio_s"], fim)
        if comum and outro["ordem"] != evento["ordem"]:
            yield f"atingida pelo evento {outro['ordem']}", comum, 0


def avaliar_eventos(eventos: list[dict], fim_da_gravacao: float) -> Iterator[dict]:
    """Confere a quantidade de eventos de cada lado e a janela de cada um."""
    minimo, maximo = config.EVENTOS_POR_LADO_MINIMO, config.EVENTOS_POR_LADO_MAXIMO
    for codigo in config.EVENTOS_IMAGINACAO:
        do_lado = [evento for evento in eventos if evento["codigo"] == codigo]
        total, lado = len(do_lado), config.EVENTOS[codigo]
        if total < minimo:
            yield problema("quantidade_de_eventos", AVISO, total, minimo, detalhe=lado)
        if total > maximo:
            yield problema("quantidade_de_eventos", AVISO, total, maximo, detalhe=lado)
        for evento in do_lado:
            local = {"evento": evento["ordem"], "inicio_s": evento["inicio_s"]}
            falhas = verificar_janela(evento, eventos, fim_da_gravacao)
            for causa, valor, limite in falhas:
                local["detalhe"] = causa
                yield problema("janela_invalida", DESCARTA, valor, limite, **local)


def encontrar_paradas(repetidas: np.ndarray, frequencia: float) -> list[tuple]:
    """Devolve a posição inicial e o total de amostras de cada trecho parado.

    "repetidas" diz, a partir da segunda amostra, se ela é igual à anterior. Por isso,
    N repetições seguidas correspondem a N + 1 amostras iguais.
    """
    # Cada mudança entre falso e verdadeiro marca o começo ou o fim de uma sequência.
    bordas = np.flatnonzero(np.diff(repetidas, prepend=False, append=False)).tolist()
    trechos = zip(bordas[::2], bordas[1::2], strict=True)
    paradas = [(comeco, fim - comeco + 1) for comeco, fim in trechos]
    minimo = config.PARADA_MINIMA_S * frequencia
    return [(posicao, total) for posicao, total in paradas if total >= minimo]


def avaliar_paradas(
    sinal: np.ndarray, frequencia: float, canais: list[str], eventos: list[dict]
) -> Iterator[dict]:
    """Procura trechos em que o valor não muda e canais sem sinal."""
    minimo = config.PARADA_MINIMA_S
    repetidas = np.diff(sinal, axis=1) == 0
    imaginacao = [e for e in eventos if e["codigo"] in config.EVENTOS_IMAGINACAO]

    # Uma parada de todos os canais gera um só registro, e não um por canal.
    parada_geral = np.zeros(repetidas.shape[1], dtype=bool)
    for posicao, total in encontrar_paradas(repetidas.all(axis=0), frequencia):
        parada_geral[posicao : posicao + total - 1] = True
        inicio, duracao = posicao / frequencia, total / frequencia
        local = {"canal": "todos", "inicio_s": inicio}
        atingidos = [
            e["ordem"]
            for e in imaginacao
            if tempo_na_janela(e, inicio, inicio + duracao)
        ]
        for ordem in atingidos:
            yield problema(
                "trecho_parado", DESCARTA, duracao, minimo, evento=ordem, **local
            )
        if not atingidos:
            yield problema("trecho_parado", AVISO, duracao, minimo, **local)

    sem_sinal = 0
    for canal, do_canal in zip(canais, repetidas, strict=True):
        # O percentual usa todas as paradas do canal, inclusive as gerais.
        parado = sum(total for _, total in encontrar_paradas(do_canal, frequencia))
        parado_pct = 100 * parado / sinal.shape[1]
        limite = config.CANAL_PARADO_PCT
        if parado_pct >= limite:
            sem_sinal += 1
            yield problema("canal_sem_sinal", AVISO, parado_pct, limite, canal=canal)
            continue
        for posicao, total in encontrar_paradas(do_canal & ~parada_geral, frequencia):
            local = {"canal": canal, "inicio_s": posicao / frequencia}
            yield problema("trecho_parado", AVISO, total / frequencia, minimo, **local)

    sem_sinal_pct = 100 * sem_sinal / len(canais)
    limite = config.CANAIS_SEM_SINAL_MAXIMO_PCT
    if sem_sinal_pct > limite:
        yield problema("muitos_canais_sem_sinal", EXCLUI, sem_sinal_pct, limite)


def avaliar_amplitude(
    sinal: np.ndarray, frequencia: float, canais: list[str]
) -> Iterator[dict]:
    """Procura valores extremos e canais muito diferentes dos demais."""
    # Medir segundo a segundo evita confundir com ruído a deriva, uma mudança lenta do
    # nível do sinal, que é comum no EEG e que o filtro da próxima etapa remove.
    por_segundo = round(frequencia)
    segundos = sinal.shape[1] // por_segundo
    blocos = sinal[:, : segundos * por_segundo].reshape(len(sinal), segundos, -1)
    variacao = np.ptp(blocos, axis=2)  # maior menos menor valor de cada segundo
    tipica = np.median(variacao, axis=1)
    # Canais parados (variação típica zero) têm regra própria e não são comparados.
    referencia = np.median(tipica[tipica > 0]) if tipica.any() else 1.0

    maximo, razao_maxima = config.AMPLITUDE_MAXIMA_UV, config.RAZAO_DESTOANTE
    for canal, do_canal, razao in zip(
        canais, variacao, tipica / referencia, strict=True
    ):
        if do_canal.max() > maximo:
            local = {"canal": canal, "inicio_s": float(do_canal.argmax())}
            yield problema("amplitude_extrema", AVISO, do_canal.max(), maximo, **local)
        if razao > razao_maxima:
            yield problema("canal_destoante", AVISO, razao, razao_maxima, canal=canal)
        if 0 < razao < 1 / razao_maxima:
            yield problema(
                "canal_destoante", AVISO, razao, 1 / razao_maxima, canal=canal
            )


def avaliar_gravacao(
    gravacao: dict, eventos: list[dict], origem: Path
) -> tuple[list[dict], dict]:
    """Aplica todas as regras a uma gravação e toma a decisão."""
    with abrir_edf(origem / gravacao["caminho"], carregar_sinal=True) as edf:
        edf.pick("eeg")
        canais = edf.ch_names
        # A conversão de volts para microvolts deixa resíduos como 1000,0000000000001.
        sinal = np.round(edf.get_data() * 1e6, 3)

    frequencia = gravacao["frequencia_hz"]
    problemas = [
        *avaliar_metadados(gravacao, canais),
        *avaliar_eventos(eventos, gravacao["duracao_s"]),
        *avaliar_paradas(sinal, frequencia, canais, eventos),
        *avaliar_amplitude(sinal, frequencia, canais),
    ]

    descartados = {p["evento"] for p in problemas if p["efeito"] == DESCARTA}
    uteis, minimo = {}, config.EVENTOS_UTEIS_MINIMO
    for codigo in config.EVENTOS_IMAGINACAO:
        do_lado = {e["ordem"] for e in eventos if e["codigo"] == codigo}
        lado, total = config.EVENTOS[codigo], len(do_lado - descartados)
        uteis[f"uteis_{lado}"] = total
        if total < minimo:
            problemas.append(
                problema("poucos_eventos_uteis", EXCLUI, total, minimo, detalhe=lado)
            )

    motivos = [descrever_problema(p) for p in problemas if p["efeito"] == EXCLUI]
    chave = {"participante": gravacao["participante"], "gravacao": gravacao["gravacao"]}
    decisao = {
        "decisao": "excluir" if motivos else "incluir",
        "motivo": "; ".join(motivos),
    }
    return [chave | p for p in problemas], chave | decisao | uteis


def conferir_catalogo(descricoes: list[tuple[dict, list[dict]]]) -> None:
    """Gera erro se o catálogo salvo não descrever os arquivos que estão em disco."""
    gravacoes = [gravacao for gravacao, _ in descricoes]
    eventos = [evento for _, da_gravacao in descricoes for evento in da_gravacao]
    pasta = config.DIRETORIO_CATALOGO
    if (
        not pasta.exists()
        or pq.read_table(pasta / "gravacoes.parquet").to_pylist() != gravacoes
        or pq.read_table(pasta / "eventos.parquet").to_pylist() != eventos
    ):
        raise ErroQualidade(
            "o catálogo não existe ou está desatualizado. "
            "Execute antes: python -m eeg_imagetica.catalogo"
        )


def avaliar_gravacoes() -> tuple[list[dict], list[dict]]:
    """Avalia uma gravação por vez; devolve todos os problemas e decisões."""
    origem = config.DIRETORIO_DADOS_ORIGINAIS
    descricoes = [descrever_gravacao(c, origem) for c in encontrar_arquivos(origem)]
    conferir_catalogo(descricoes)

    problemas, decisoes = [], []
    for gravacao, eventos in descricoes:
        encontrados, decisao = avaliar_gravacao(gravacao, eventos, origem)
        problemas.extend(encontrados)
        decisoes.append(decisao)
    return problemas, decisoes


def montar_tabelas(problemas: list[dict], decisoes: list[dict]) -> dict[str, pa.Table]:
    return {
        "problemas": pa.Table.from_pylist(problemas, ESQUEMA_PROBLEMAS),
        "decisoes": pa.Table.from_pylist(decisoes, ESQUEMA_DECISOES),
    }


def avaliar_qualidade() -> None:
    """Avalia as gravações, salva os resultados e mostra um resumo."""
    problemas, decisoes = avaliar_gravacoes()
    salvar_tabelas(montar_tabelas(problemas, decisoes), config.DIRETORIO_QUALIDADE)
    try:
        salvar_relatorio(problemas, decisoes, config.RELATORIO_QUALIDADE)
    except OSError as erro:
        raise ErroQualidade(
            f"o relatório não foi salvo ({erro}). As tabelas e o relatório podem estar"
            " diferentes; execute de novo"
        ) from erro

    excluidas = sum(decisao["decisao"] == "excluir" for decisao in decisoes)
    print(f"Tabelas salvas em {config.DIRETORIO_QUALIDADE}")
    print(f"Relatório salvo em {config.RELATORIO_QUALIDADE}")
    print(f"Gravações: {len(decisoes)} | Excluídas: {excluidas}")
    print(f"Problemas registrados: {len(problemas)}")


def main(argumentos: list[str] | None = None) -> int:
    """Executa a avaliação e devolve 0 se ela terminou, mesmo que ache problemas."""
    argparse.ArgumentParser(
        prog="python -m eeg_imagetica.qualidade",
        description="Avalia as gravações, registra problemas e decide as exclusões.",
    ).parse_args(argumentos)

    try:
        avaliar_qualidade()
    except (ErroQualidade, ErroCatalogo, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
