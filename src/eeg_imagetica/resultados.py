"""Resume as previsões e monta o relatório e a figura. É usado por modelo.py."""
# ruff: noqa: E501 (as linhas longas são parágrafos do relatório)

from typing import NamedTuple

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from scipy import stats

from eeg_imagetica import config
from eeg_imagetica.catalogo import substituir_arquivo
from eeg_imagetica.relatorio import formatar

AZUL, CINZA = "#2a78d6", "#52514e"


class Resumo(NamedTuple):
    """Resultado da avaliação. As acurácias vão de 0 a 1."""

    pessoas: pd.DataFrame  # uma linha por participante
    confusao: pd.DataFrame  # lado verdadeiro nas linhas, previsto nas colunas
    media: float
    mediana: float
    desvio: float
    intervalo: tuple[float, float]
    chute: float  # média de sempre chutar a classe mais comum do treino
    acaso: float  # referência usada nas comparações


def resumir(previsoes: pd.DataFrame) -> Resumo:
    """Calcula os números do relatório. A unidade é a pessoa, e não o evento."""
    verdadeiro = previsoes["verdadeiro"]
    pessoas = (
        pd.DataFrame(
            {
                "participante": previsoes["participante"],
                "acertos": previsoes["previsto"] == verdadeiro,
                "acertos_chute": previsoes["chute"] == verdadeiro,
                "eventos": 1,
            }
        )
        .groupby("participante")
        .sum()
    )
    pessoas["acuracia"] = pessoas["acertos"] / pessoas["eventos"]
    media, desvio = pessoas["acuracia"].mean(), pessoas["acuracia"].std()

    # Intervalo t de Student: a média, mais ou menos uma margem que cresce com a
    # variação entre as pessoas e diminui com o número delas.
    n = len(pessoas)
    t = stats.t.ppf((1 + config.CONFIANCA) / 2, n - 1)
    margem = t * desvio / np.sqrt(n)

    # O chute fica abaixo de 50% se o lado mais comum mudar entre treino e teste. A
    # referência nunca desce disso, para não facilitar a comparação.
    chute = (pessoas["acertos_chute"] / pessoas["eventos"]).mean()
    acaso = max(0.5, chute)
    # Chance de acertar pelo menos esse tanto só por sorte.
    pessoas["p"] = [
        stats.binomtest(int(acertos), int(eventos), acaso, "greater").pvalue
        for acertos, eventos in zip(pessoas["acertos"], pessoas["eventos"], strict=True)
    ]
    pessoas["acima_do_acaso"] = pessoas["p"] < config.SIGNIFICANCIA

    lados = [config.EVENTOS[codigo] for codigo in config.EVENTOS_IMAGINACAO]
    confusao = pd.crosstab(verdadeiro, previsoes["previsto"])
    return Resumo(
        pessoas=pessoas,
        confusao=confusao.reindex(index=lados, columns=lados, fill_value=0),
        media=media,
        mediana=pessoas["acuracia"].median(),
        desvio=desvio,
        intervalo=(max(0.0, media - margem), min(1.0, media + margem)),
        chute=chute,
        acaso=acaso,
    )


def pct(fracao: float) -> str:
    return f"{formatar(100 * fracao)}%"


def concluir(resumo: Resumo) -> str:
    """Escolhe a conclusão por uma regra: o intervalo está inteiro acima do acaso?"""
    inferior, superior = resumo.intervalo
    numeros = (
        f"o acerto médio foi de {pct(resumo.media)}, com intervalo de 95% entre"
        f" {pct(inferior)} e {pct(superior)}, e o acaso é {pct(resumo.acaso)}"
    )
    if inferior > resumo.acaso:
        frase = (
            "O modelo distinguiu os dois lados, em média, acima do acaso em pessoas que"
            f" nunca viu: {numeros}. O intervalo inteiro está acima do acaso."
        )
    else:
        frase = (
            "Não há evidência suficiente de que o modelo distinga os dois lados em"
            f" pessoas que nunca viu: {numeros}. O intervalo não está inteiro acima do"
            " acaso."
        )
    total = len(resumo.pessoas)
    if total < config.PARTICIPANTES_PARA_CONCLUIR:
        frase = f"Resultado preliminar, com apenas {total} participantes. {frase}"
    return frase


def montar_resultados(resumo: Resumo) -> str:
    """Escreve o relatório, sem data nem caminhos locais, para ser reproduzível."""
    pessoas, total = resumo.pessoas, len(resumo.pessoas)
    acima = int(pessoas["acima_do_acaso"].sum())
    por_sorte = formatar(config.SIGNIFICANCIA * total)
    esquerda, direita = resumo.confusao.index
    confusao = resumo.confusao.to_numpy()
    acertos_por_lado = confusao.diagonal() / confusao.sum(axis=1)
    linhas = "\n".join(
        f"| {p.Index} | {p.eventos} | {p.acertos} | {pct(p.acuracia)} | {'sim' if p.acima_do_acaso else 'não'} |"
        for p in pessoas.itertuples()
    )
    return f"""\
# Resultados

Este relatório é gerado por `python -m eeg_imagetica.modelo`; não o edite à mão.

**Pergunta:** um modelo simples distingue a imaginação de movimento da mão esquerda e da direita em pessoas cujos dados ele nunca viu?

**Resposta:** {concluir(resumo)}

## Acerto por participante

| Medida | Valor |
|---|---|
| Participantes | {total} |
| Eventos de imaginação | {pessoas["eventos"].sum()} |
| Acerto médio | {pct(resumo.media)} |
| Intervalo de 95% da média | {pct(resumo.intervalo[0])} a {pct(resumo.intervalo[1])} |
| Mediana | {pct(resumo.mediana)} |
| Desvio padrão entre participantes | {formatar(100 * resumo.desvio)} pontos percentuais |
| Menor e maior acerto | {pct(pessoas["acuracia"].min())} e {pct(pessoas["acuracia"].max())} |
| Sempre chutar o lado mais comum do treino | {pct(resumo.chute)} |
| Acaso usado na comparação | {pct(resumo.acaso)} |

![Acerto de cada participante, em ordem crescente, com a média e o acaso]({config.FIGURA_RESULTADOS.name})

Individualmente, {acima} de {total} participantes tiveram acerto acima do que o acaso explicaria (teste binomial, com limite de {pct(config.SIGNIFICANCIA)}). Se o modelo só chutasse, ainda esperaríamos em média até {por_sorte} resultados assim, por sorte. Por isso, esses testes individuais são exploratórios: não há correção por serem muitos, e os eventos de uma mesma pessoa podem não ser independentes.

## Acertos e erros por lado

| Lado verdadeiro | Previsto: {esquerda} | Previsto: {direita} | Acerto |
|---|---|---|---|
| {esquerda} | {confusao[0, 0]} | {confusao[0, 1]} | {pct(acertos_por_lado[0])} |
| {direita} | {confusao[1, 0]} | {confusao[1, 1]} | {pct(acertos_por_lado[1])} |

O modelo previu "{esquerda}" em {pct(confusao[:, 0].sum() / confusao.sum())} dos eventos.

## Como foi feito

- **Modelo:** CSP com {config.COMPONENTES_CSP} componentes, que combina os canais, seguido de LDA, que separa os dois lados. Os demais parâmetros são os padrões das bibliotecas.
- **Avaliação:** os participantes foram divididos em {config.DIVISOES} grupos. Cada grupo foi testado com um modelo treinado só com os outros, então ninguém aparece no treino e no teste ao mesmo tempo.
- **Uma única configuração:** essas escolhas foram fixadas antes de ver qualquer resultado, e nenhuma alternativa foi testada.
- **Intervalo:** é o intervalo t de Student da média entre participantes. A unidade é a pessoa, porque os eventos da mesma pessoa se parecem entre si.
- **Acaso:** é o acerto de sempre chutar o lado mais comum do treino, nas mesmas divisões, e nunca menos de 50%.

## Limitações

- Os treinos das divisões têm pessoas em comum, então os acertos não são totalmente independentes, e o intervalo é aproximado.
- O acerto pode não vir só da imaginação do movimento. O alvo aparece à esquerda ou à direita da tela, então olhos, músculos ou a resposta visual podem contribuir. Isso não foi testado.
- Um acerto acima do acaso não quer dizer que o modelo sirva para uso prático.
- O resultado vale para as condições desta base e pode não se repetir em outras.

## Todos os participantes

| Participante | Eventos | Acertos | Acerto | Acima do acaso no teste individual |
|---|---|---|---|---|
{linhas}
"""


def desenhar_figura(resumo: Resumo) -> Figure:
    """Mostra o acerto de cada participante, em ordem crescente."""
    pessoas = resumo.pessoas.sort_values("acuracia", kind="stable")
    acertos, posicoes = 100 * pessoas["acuracia"], range(len(pessoas))
    # A largura cresce com o número de participantes, para os nomes não se sobreporem.
    largura = max(8, 0.15 * len(pessoas) + 1)
    figura = Figure(figsize=(largura, 5), dpi=150, layout="constrained")
    eixo = figura.subplots()

    media, acaso = 100 * resumo.media, 100 * resumo.acaso
    inferior, superior = (100 * limite for limite in resumo.intervalo)
    eixo.axhspan(
        inferior,
        superior,
        color=AZUL,
        alpha=0.12,
        lw=0,
        label="intervalo de 95% da média",
    )
    eixo.axhline(media, color=AZUL, lw=2, label=f"média: {pct(resumo.media)}")
    eixo.axhline(acaso, color=CINZA, lw=2, ls="--", label=f"acaso: {pct(resumo.acaso)}")
    # Cheio ou vazado: a diferença não depende de cor.
    eixo.scatter(
        posicoes,
        acertos,
        s=45,
        zorder=3,
        edgecolors=AZUL,
        linewidths=1.5,
        facecolors=[AZUL if acima else "white" for acima in pessoas["acima_do_acaso"]],
    )
    eixo.scatter(
        [], [], s=45, color=AZUL, label="participante acima do acaso (teste individual)"
    )
    eixo.scatter(
        [], [], s=45, edgecolors=AZUL, facecolors="white", label="demais participantes"
    )

    eixo.set_title(
        "Acerto do modelo em cada participante, sem tê-lo visto no treino", loc="left"
    )
    eixo.set_ylabel("Eventos classificados corretamente (%)")
    eixo.set_xlabel("Participante, do menor para o maior acerto")
    eixo.set_xticks(posicoes, pessoas.index, rotation=90, fontsize=8)
    eixo.set_xlim(-0.7, len(pessoas) - 0.3)
    eixo.set_ylim(0, 100)
    eixo.grid(axis="y", color="#e1e0d9", lw=0.8)
    eixo.set_axisbelow(True)
    eixo.spines[["top", "right"]].set_visible(False)
    figura.legend(loc="outside lower center", ncols=2, frameon=False, fontsize=9)
    return figura


def salvar_resultados(resumo: Resumo) -> None:
    with substituir_arquivo(config.FIGURA_RESULTADOS) as parcial:
        desenhar_figura(resumo).savefig(parcial, format="png")
    with substituir_arquivo(config.RELATORIO_RESULTADOS) as parcial:
        parcial.write_text(montar_resultados(resumo), encoding="utf-8")
