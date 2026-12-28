"""Treina e avalia o modelo em pessoas que ele nunca viu.

Uso, com o ambiente virtual ativado e depois do pré-processamento:

    python -m eeg_imagetica.modelo

- data/previsoes/previsoes.parquet: a previsão de cada evento;
- reports/resultados.md e reports/acuracia_por_participante.png: resumo para leitura,
  montado em resultados.py.

O modelo tem duas partes. O CSP procura combinações de canais cuja potência seja alta em
um lado e baixa no outro. O LDA usa essas potências para traçar a separação entre os
lados. As duas são ajustadas só com as pessoas do treino.
"""

import argparse
import sys

import mne
import numpy as np
import pandas as pd
import pyarrow as pa
from mne.decoding import CSP
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline

from eeg_imagetica import config
from eeg_imagetica.catalogo import salvar_tabelas
from eeg_imagetica.preprocessamento import ErroPreprocessamento, carregar_dados
from eeg_imagetica.resultados import concluir, resumir, salvar_resultados


class ErroModelo(Exception):
    """Falha que impede avaliar o modelo."""


def criar_modelo() -> Pipeline:
    """Monta CSP e LDA, sem ajuste. O que não aparece aqui fica no padrão."""
    return Pipeline(
        [
            ("csp", CSP(n_components=config.COMPONENTES_CSP)),
            ("lda", LinearDiscriminantAnalysis()),
        ]
    )


def avaliar_modelo(X: np.ndarray, y: np.ndarray, grupos: np.ndarray) -> pd.DataFrame:
    """Prevê cada evento uma vez, quando a sua pessoa está no teste."""
    participantes = len(np.unique(grupos))
    if participantes < config.DIVISOES:
        raise ErroModelo(
            f"são necessários ao menos {config.DIVISOES} participantes,"
            f" e há {participantes}"
        )
    if len(np.unique(y)) < 2:
        raise ErroModelo("os dados têm eventos de um lado só; não há o que distinguir")

    previsoes = pd.DataFrame({"participante": grupos, "verdadeiro": y})
    # GroupKFold mantém todos os eventos de uma pessoa do mesmo lado: treino ou teste.
    # As divisões são treinadas em sequência, para não multiplicar o uso de memória.
    divisoes = GroupKFold(config.DIVISOES).split(X, y, grupos)
    for numero, (treino, teste) in enumerate(divisoes, start=1):
        modelo = criar_modelo()
        with mne.use_log_level("WARNING"):
            modelo.fit(X[treino], y[treino])
        chute = DummyClassifier(strategy="most_frequent").fit(treino, y[treino])
        previsoes.loc[teste, "previsto"] = modelo.predict(X[teste])
        previsoes.loc[teste, "chute"] = chute.predict(teste)
        previsoes.loc[teste, "divisao"] = numero
    return previsoes.astype({"divisao": "int64"})


def main(argumentos: list[str] | None = None) -> int:
    """Avalia o modelo e salva os resultados; devolve 0 se tudo deu certo."""
    argparse.ArgumentParser(
        prog="python -m eeg_imagetica.modelo",
        description="Avalia o modelo em participantes que ficaram fora do treino.",
    ).parse_args(argumentos)

    try:
        previsoes = avaliar_modelo(*carregar_dados())
        resumo = resumir(previsoes)
        tabela = pa.Table.from_pandas(previsoes, preserve_index=False)
        salvar_tabelas({"previsoes": tabela}, config.DIRETORIO_PREVISOES)
        salvar_resultados(resumo)
    except (ErroModelo, ErroPreprocessamento) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    except OSError as erro:
        print(
            f"Erro ao salvar: {erro}. A tabela, a figura e o relatório podem ser de"
            " execuções diferentes; execute de novo.",
            file=sys.stderr,
        )
        return 1
    print(f"Previsões salvas em {config.DIRETORIO_PREVISOES}")
    print(f"Relatório salvo em {config.RELATORIO_RESULTADOS}")
    print(concluir(resumo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
