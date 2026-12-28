"""Filtra os sinais e recorta o trecho analisado de cada evento de imaginação.

Uso, com o ambiente virtual ativado e depois da avaliação de qualidade:

    python -m eeg_imagetica.preprocessamento

Gera data/preprocessados/S001.npz e assim por diante, um arquivo por participante. O
próximo passo lê todos com carregar_dados().

Cada gravação é tratada sozinha. Nada aqui usa dados de mais de um participante:
normalização, seleção de canais e qualquer ajuste entre pessoas pertencem ao treino do
modelo. Feitos aqui, levariam ao treino informações das pessoas reservadas para o teste.
"""

import argparse
import sys
from collections import Counter, defaultdict

import numpy as np
import pyarrow.parquet as pq
from mne.datasets import eegbci

from eeg_imagetica import config
from eeg_imagetica.catalogo import ErroCatalogo, abrir_edf, substituir_pasta
from eeg_imagetica.qualidade import (
    DESCARTA,
    ErroQualidade,
    avaliar_gravacoes,
    montar_tabelas,
)


class ErroPreprocessamento(Exception):
    """Falha que impede gerar ou carregar os trechos."""


def selecionar_eventos() -> dict[str, dict[str, list[dict]]]:
    """Agrupa por participante e gravação os eventos aprovados na qualidade."""
    # Refazer a avaliação é rápido (cerca de 1 s a cada 30 gravações) e garante que as
    # tabelas salvas correspondem aos arquivos, ao catálogo e aos limites atuais.
    problemas, decisoes = avaliar_gravacoes()
    for nome, tabela in montar_tabelas(problemas, decisoes).items():
        arquivo = config.DIRETORIO_QUALIDADE / f"{nome}.parquet"
        if not arquivo.exists() or not pq.read_table(arquivo).equals(tabela):
            raise ErroPreprocessamento(
                "a avaliação de qualidade não existe ou está desatualizada. "
                "Execute antes: python -m eeg_imagetica.qualidade"
            )

    incluidas = {
        (d["participante"], d["gravacao"])
        for d in decisoes
        if d["decisao"] == "incluir"
    }
    descartados = {
        (p["participante"], p["gravacao"], p["evento"])
        for p in problemas
        if p["efeito"] == DESCARTA
    }
    selecionados = defaultdict(lambda: defaultdict(list))
    # A tabela já vem ordenada por participante, gravação e evento.
    for evento in pq.read_table(
        config.DIRETORIO_CATALOGO / "eventos.parquet"
    ).to_pylist():
        gravacao = (evento["participante"], evento["gravacao"])
        if (
            evento["codigo"] in config.EVENTOS_IMAGINACAO
            and gravacao in incluidas
            and (*gravacao, evento["ordem"]) not in descartados
        ):
            selecionados[evento["participante"]][evento["gravacao"]].append(evento)
    return selecionados


def recortar_gravacao(
    participante: str, gravacao: str, eventos: list[dict]
) -> tuple[np.ndarray, list[str]]:
    """Devolve os trechos (eventos x canais x amostras), em µV, e os canais."""
    caminho = f"{participante}/{participante}{gravacao}.edf"
    arquivo = config.DIRETORIO_DADOS_ORIGINAIS / caminho
    with abrir_edf(arquivo, carregar_sinal=True) as edf:
        edf.pick("eeg")
        eegbci.standardize(edf)  # troca nomes como "Fc5." e "Cz.." por "FC5" e "Cz"
        # O filtro usa amostras vizinhas e distorce as bordas do que recebe. Por isso
        # ele é aplicado à gravação inteira, antes do recorte. Ele não desloca o sinal
        # no tempo, porque usa igualmente amostras de antes e de depois.
        edf.filter(
            config.FREQUENCIA_MINIMA_HZ, config.FREQUENCIA_MAXIMA_HZ, verbose="WARNING"
        )
        sinal = edf.get_data() * 1e6  # de volts para microvolts
        frequencia, canais = edf.info["sfreq"], edf.ch_names

    # O começo é arredondado para a amostra mais próxima, e o total é fixo. A amostra do
    # instante final não entra: de 0,5 a 3,5 s, a 160 Hz, são 480 amostras, e não 481.
    total = round((config.JANELA_FIM_S - config.JANELA_INICIO_S) * frequencia)
    trechos = []
    for evento in eventos:
        inicio = round((evento["inicio_s"] + config.JANELA_INICIO_S) * frequencia)
        trechos.append(sinal[:, inicio : inicio + total])
    # A precisão simples (float32) ocupa metade do espaço e basta para estes valores.
    return np.stack(trechos).astype(np.float32), canais


def preprocessar() -> None:
    """Gera um arquivo por participante e mostra um resumo."""
    selecionados = selecionar_eventos()
    rotulos = Counter()
    with substituir_pasta(config.DIRETORIO_PREPROCESSADOS) as nova:
        for participante, gravacoes in selecionados.items():
            partes = []
            for gravacao, eventos in gravacoes.items():
                trechos, canais = recortar_gravacao(participante, gravacao, eventos)
                partes.append(trechos)
            todos = [evento for eventos in gravacoes.values() for evento in eventos]
            np.savez(
                nova / f"{participante}.npz",
                X=np.concatenate(partes),
                y=[evento["rotulo"] for evento in todos],
                participante=[evento["participante"] for evento in todos],
                gravacao=[evento["gravacao"] for evento in todos],
                ordem=[evento["ordem"] for evento in todos],
                canais=canais,
            )
            rotulos.update(evento["rotulo"] for evento in todos)

    print(f"Trechos salvos em {config.DIRETORIO_PREPROCESSADOS}")
    print(f"Participantes: {len(selecionados)} | Trechos: {rotulos.total()}")
    print(" | ".join(f"{rotulo}: {n}" for rotulo, n in sorted(rotulos.items())))


def carregar_dados() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Carrega X (trechos), y (rótulos) e grupos (participante de cada trecho).

    A ordem é sempre a mesma: participante, gravação e evento.
    """
    arquivos = sorted(config.DIRETORIO_PREPROCESSADOS.glob("*.npz"))
    if not arquivos:
        raise ErroPreprocessamento(
            "nenhum trecho encontrado. "
            "Execute antes: python -m eeg_imagetica.preprocessamento"
        )
    partes = []
    for arquivo in arquivos:
        with np.load(arquivo) as dados:
            partes.append((dados["X"], dados["y"], dados["participante"]))
    X, y, grupos = (np.concatenate(parte) for parte in zip(*partes, strict=True))
    return X, y, grupos


def main(argumentos: list[str] | None = None) -> int:
    """Executa o pré-processamento e devolve 0 se tudo deu certo."""
    argparse.ArgumentParser(
        prog="python -m eeg_imagetica.preprocessamento",
        description="Filtra os sinais e recorta os eventos de imaginação.",
    ).parse_args(argumentos)

    try:
        preprocessar()
    except (ErroPreprocessamento, ErroQualidade, ErroCatalogo, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
