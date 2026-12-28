"""Monta o relatório de qualidade em Markdown. É usado por qualidade.py."""
# ruff: noqa: E501 (as linhas longas são parágrafos do relatório)

import os
from collections import Counter, defaultdict
from pathlib import Path

from eeg_imagetica import config

# Nome e unidade de cada tipo de problema.
TIPOS = {
    "frequencia": ("Frequência de amostragem", "Hz"),
    "canais": ("Canais diferentes dos esperados", "fora do lugar"),
    "duracao": ("Duração da gravação", "s"),
    "quantidade_de_eventos": ("Quantidade de eventos", "eventos"),
    "janela_invalida": ("Janela inválida", "s"),
    "poucos_eventos_uteis": ("Poucos eventos úteis", "eventos"),
    "trecho_parado": ("Trecho parado", "s"),
    "canal_sem_sinal": ("Canal sem sinal", "% da gravação"),
    "muitos_canais_sem_sinal": ("Muitos canais sem sinal", "% dos canais"),
    "amplitude_extrema": ("Amplitude extrema", "µV"),
    "canal_destoante": ("Canal destoante", "vezes"),
}


def formatar(numero: float) -> str:
    """Escreve um número com até duas casas e vírgula decimal."""
    return f"{numero:.2f}".rstrip("0").rstrip(".").replace(".", ",")


INTRODUCAO = """\
# Qualidade das gravações

Este relatório é gerado por `python -m eeg_imagetica.qualidade`; não o edite à mão. Ele mostra os problemas encontrados nas gravações de EEG (atividade elétrica do cérebro, medida por eletrodos na cabeça) e quais delas ficam fora da análise. Em cada gravação, a pessoa alterna repouso com eventos de imaginação: ela imagina que move a mão esquerda ou a direita.
"""

CRITERIOS = f"""\
## Critérios

Um problema pode ser só um aviso, descartar um evento ou excluir a gravação inteira. Os limites foram definidos sem olhar o desempenho de nenhum modelo. A janela de análise vai de {formatar(config.JANELA_INICIO_S)} a {formatar(config.JANELA_FIM_S)} s depois do início de cada evento.

**Baseados na documentação da base**

- Frequência diferente de {formatar(config.FREQUENCIA_AMOSTRAGEM_HZ)} Hz: exclui a gravação. Reamostrar acrescentaria uma etapa só para poucas gravações, que também têm outros tempos de tarefa e repouso, segundo [um artigo que usou a base](https://arxiv.org/abs/2212.04172).
- Número, nomes ou ordem dos canais diferentes dos {len(config.CANAIS)} esperados: exclui a gravação, porque o modelo misturaria regiões da cabeça. A documentação informa os eletrodos; a grafia dos nomes e a ordem foram observadas nos arquivos.
- Duração fora de {formatar(config.DURACAO_MINIMA_S)} a {formatar(config.DURACAO_MAXIMA_S)} s: aviso. A documentação fala em dois minutos; a folga é escolha nossa.

**Observado nos 10 primeiros participantes, e não informado na documentação**

- Menos de {config.EVENTOS_POR_LADO_MINIMO} ou mais de {config.EVENTOS_POR_LADO_MAXIMO} eventos de imaginação de um lado: aviso.

**Escolhas nossas**

- Janela que não cabe no evento, passa do fim da gravação ou é atingida por outro evento: descarta o evento.
- Menos de {config.EVENTOS_UTEIS_MINIMO} eventos de imaginação utilizáveis de um dos lados: exclui a gravação.
- Mesmo valor repetido por {formatar(config.PARADA_MINIMA_S)} s ou mais: aviso. Se todos os canais pararem dentro da janela de análise, descarta o evento.
- Canal parado em {formatar(config.CANAL_PARADO_PCT)}% da gravação ou mais: aviso de canal sem sinal.
- Mais de {formatar(config.CANAIS_SEM_SINAL_MAXIMO_PCT)}% dos canais sem sinal: exclui a gravação.
- Canal que varia mais de {formatar(config.AMPLITUDE_MAXIMA_UV)} µV em 1 segundo: aviso.
- Canal cuja variação típica em 1 segundo é mais de {formatar(config.RAZAO_DESTOANTE)} vezes maior ou menor que a dos demais: aviso.

Os limites de valor repetido, de amplitude e de canal destoante foram escolhidos depois de ver os sinais dos 10 primeiros participantes.

## O que esta avaliação não detecta

- Rótulos trocados entre esquerda e direita, ou uma pessoa que não seguiu a instrução.
- Ruído de amplitude comum, como o da rede elétrica ou o de tensão muscular.
- A qualidade depois do filtro: as medidas usam o sinal original.
"""


def descrever_problema(problema: dict) -> str:
    """Resume um problema em uma frase, usada como motivo de exclusão."""
    nome, unidade = TIPOS[problema["tipo"]]
    detalhe = f" ({problema['detalhe']})" if "detalhe" in problema else ""
    valor, limite = formatar(problema["valor"]), formatar(problema["limite"])
    return f"{nome}{detalhe}: {valor} {unidade}, com limite de {limite}"


def descrever_local(problema: dict) -> str:
    """Diz em que evento e canal o problema está, com o detalhe, se houver."""
    partes = []
    if "evento" in problema:
        partes.append(f"evento {problema['evento']} da {problema['gravacao']}")
    if "canal" in problema:
        canal = problema["canal"].rstrip(".")
        partes.append("todos os canais" if canal == "todos" else canal)
    if "detalhe" in problema:
        partes.append(problema["detalhe"])
    return ": ".join(partes) or "gravação inteira"


def montar_tabela(problemas: list[dict]) -> str:
    """Reúne os problemas em uma linha por participante, tipo e efeito."""
    grupos = defaultdict(list)
    for problema in problemas:
        # As quantidades de cada lado ficam em linhas próprias, para não se misturarem.
        por_lado = problema["tipo"] == "quantidade_de_eventos"
        lado = problema["detalhe"] if por_lado else ""
        chave = (problema["participante"], problema["tipo"], problema["efeito"], lado)
        grupos[chave].append(problema)

    linhas = [
        "| Participante | Problema | Efeito | Gravações | Onde | Valor medido |",
        "|---|---|---|---|---|---|",
    ]
    for (participante, tipo, efeito, _), grupo in grupos.items():
        nome, unidade = TIPOS[tipo]
        # dict.fromkeys elimina repetições e mantém a ordem.
        gravacoes = ", ".join(dict.fromkeys(p["gravacao"] for p in grupo))
        locais = ", ".join(dict.fromkeys(descrever_local(p) for p in grupo))
        valores = [p["valor"] for p in grupo]
        extremos = dict.fromkeys([formatar(min(valores)), formatar(max(valores))])
        medido = f"{' a '.join(extremos)} {unidade}"
        colunas = [participante, nome, efeito, gravacoes, locais, medido]
        linhas.append(f"| {' | '.join(colunas)} |")
    return "\n".join(linhas)


def montar_relatorio(problemas: list[dict], decisoes: list[dict]) -> str:
    """Escreve o relatório, sem data nem caminhos locais, para ser reproduzível."""
    incluidas = [d for d in decisoes if d["decisao"] == "incluir"]
    excluidas = [d for d in decisoes if d["decisao"] == "excluir"]
    esquerda = sum(d["uteis_esquerda"] for d in incluidas)
    direita = sum(d["uteis_direita"] for d in incluidas)
    efeitos = Counter(p["efeito"] for p in problemas)
    contagem = ", ".join(f"{efeito}: {n}" for efeito, n in sorted(efeitos.items()))

    participantes = sorted({d["participante"] for d in decisoes})
    presentes = {d["participante"] + d["gravacao"] for d in decisoes}
    esperadas = [p + gravacao for p in participantes for gravacao in config.GRAVACOES]
    ausentes = [nome for nome in esperadas if nome not in presentes]

    resumo = f"""\
## Resumo

- Participantes avaliados: {len(participantes)}
- Gravações avaliadas: {len(decisoes)} (incluídas: {len(incluidas)}, excluídas: {len(excluidas)})
- Gravações ausentes: {", ".join(ausentes) or "nenhuma"}
- Eventos de imaginação utilizáveis: {esquerda} da mão esquerda e {direita} da direita
- Problemas registrados: {len(problemas)} ({contagem or "nenhum"})
"""
    exclusoes = "\n".join(
        f"- {d['participante']}{d['gravacao']}: {d['motivo']}" for d in excluidas
    )
    tabela = (
        montar_tabela(problemas) if problemas else "Nenhum problema foi encontrado."
    )
    secoes = [
        INTRODUCAO,
        resumo,
        f"## Exclusões\n\n{exclusoes or 'Nenhuma gravação foi excluída.'}\n",
        f"## Problemas encontrados\n\n{tabela}\n",
        CRITERIOS,
    ]
    return "\n".join(secoes)


def salvar_relatorio(
    problemas: list[dict], decisoes: list[dict], destino: Path
) -> None:
    """Grava em um arquivo temporário e só então substitui o relatório anterior."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(f".{destino.name}.{os.getpid()}.parcial")
    try:
        parcial.write_text(montar_relatorio(problemas, decisoes), encoding="utf-8")
        parcial.replace(destino)
    finally:
        parcial.unlink(missing_ok=True)
