"""Testes do modelo e do relatório, feitos com dados sintéticos."""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest
from mne.decoding import CSP
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from eeg_imagetica import config, modelo, resultados

EVENTOS_POR_PESSOA = 40


def criar_dados(participantes=6, separavel=True):
    """Cria ruído em 8 canais; se separável, cada lado tem um canal mais forte."""
    gerador = np.random.default_rng(0)
    total = participantes * EVENTOS_POR_PESSOA
    X = gerador.normal(size=(total, 8, 200)).astype(np.float32)
    y = gerador.permutation(np.tile(["esquerda", "direita"], total // 2))
    if separavel:
        X[y == "esquerda", 2] *= 3
        X[y == "direita", 5] *= 3
    pessoas = [f"S{numero:03d}" for numero in range(1, participantes + 1)]
    return X, y, np.repeat(pessoas, EVENTOS_POR_PESSOA)


def criar_previsoes(acertos_por_pessoa, eventos=10):
    """Monta previsões em que cada pessoa acerta a quantidade pedida.

    Metade dos eventos é de cada lado, então o chute sempre acerta 50%.
    """
    verdadeiro = ["esquerda", "direita"] * (eventos // 2)
    contrario = ["direita", "esquerda"] * (eventos // 2)
    tabelas = [
        pd.DataFrame(
            {
                "participante": f"S{numero:03d}",
                "verdadeiro": verdadeiro,
                "previsto": verdadeiro[:acertos] + contrario[acertos:],
                "chute": "esquerda",
            }
        )
        for numero, acertos in enumerate(acertos_por_pessoa, start=1)
    ]
    return pd.concat(tabelas, ignore_index=True)


# --- Avaliação ---


def test_ajusta_so_no_treino_e_preve_cada_evento_uma_vez(monkeypatch):
    X, y, grupos = criar_dados()
    X[:, 0, 0] = np.arange(len(X))  # identifica cada evento
    usados_no_ajuste = []

    class CSPEspiao(CSP):
        def fit(self, X, y):
            usados_no_ajuste.append(set(X[:, 0, 0].astype(int)))
            return super().fit(X, y)

    monkeypatch.setattr(modelo, "CSP", CSPEspiao)

    previsoes = modelo.avaliar_modelo(X, y, grupos)
    assert previsoes["participante"].tolist() == grupos.tolist()
    assert previsoes["verdadeiro"].tolist() == y.tolist()
    assert previsoes.notna().all().all()
    # Cada pessoa é testada em uma só divisão.
    assert (previsoes.groupby("participante")["divisao"].nunique() == 1).all()
    assert len(usados_no_ajuste) == config.DIVISOES
    for numero, usados in enumerate(usados_no_ajuste, start=1):
        fora_do_teste = previsoes.index[previsoes["divisao"] != numero]
        assert usados == set(fora_do_teste)


def test_chute_usa_o_lado_mais_comum_so_do_treino():
    X, _, grupos = criar_dados(5)
    # A primeira pessoa tem 26 eventos da esquerda e 14 da direita; as outras, 19 e 21.
    # No total há mais eventos da esquerda, mas, sem a primeira, há mais da direita.
    y = np.repeat(["esquerda", "direita"] * 5, [26, 14] + [19, 21] * 4)

    previsoes = modelo.avaliar_modelo(X, y, grupos)
    chutes = previsoes.groupby("participante")["chute"].unique().str.join(" ")
    assert chutes.tolist() == ["direita"] + ["esquerda"] * 4


def test_configuracao_fixada():
    csp, lda = modelo.criar_modelo().named_steps.values()
    assert csp.get_params() == CSP(n_components=6).get_params()
    assert type(lda) is LinearDiscriminantAnalysis
    assert lda.get_params() == LinearDiscriminantAnalysis().get_params()
    assert config.DIVISOES == 5


def test_acerta_dados_separaveis_e_fica_no_acaso_com_ruido():
    separaveis = resultados.resumir(modelo.avaliar_modelo(*criar_dados()))
    ruido = resultados.resumir(modelo.avaliar_modelo(*criar_dados(separavel=False)))

    assert separaveis.media > 0.95
    assert ruido.media == pytest.approx(0.5, abs=0.1)


@pytest.mark.parametrize("problema", ["poucos participantes", "um lado só"])
def test_recusa_dados_insuficientes(monkeypatch, capsys, problema):
    X, y, grupos = criar_dados(4 if problema == "poucos participantes" else 6)
    if problema == "um lado só":
        y[:] = "direita"
    monkeypatch.setattr(modelo, "carregar_dados", lambda: (X, y, grupos))

    assert modelo.main([]) == 1
    esperado = "ao menos 5" if problema == "poucos participantes" else "um lado só"
    assert esperado in capsys.readouterr().err


# --- Resumo e relatório ---


def test_contas_do_resumo_conferidas_a_mao():
    """Acertos de 100%, 80%, 60% e 40%: a média e a mediana são 70%.

    Desvio: raiz de (0,09 + 0,01 + 0,01 + 0,09) / 3 = 0,2582. Com 4 pessoas, o valor da
    tabela t é 3,182, e a margem, 3,182 x 0,2582 / 2 = 0,4108.
    """
    resumo = resultados.resumir(criar_previsoes([10, 8, 6, 4]))

    assert resumo.pessoas["acuracia"].tolist() == [1.0, 0.8, 0.6, 0.4]
    assert (resumo.media, resumo.mediana) == pytest.approx((0.7, 0.7))
    assert resumo.desvio == pytest.approx(0.2582, abs=1e-4)
    # O limite superior seria 1,11 e é cortado em 100%.
    assert resumo.intervalo == pytest.approx((0.2892, 1.0), abs=1e-4)
    assert (resumo.chute, resumo.acaso) == (0.5, 0.5)
    # Por sorte, a chance de acertar 8 ou mais em 10 é 56/1024 = 5,5%, acima do limite.
    assert resumo.pessoas["p"].iloc[1] == pytest.approx(56 / 1024)
    assert resumo.pessoas["acima_do_acaso"].tolist() == [True, False, False, False]
    # Linhas: esquerda e direita verdadeiras. Colunas: esquerda e direita previstas.
    assert resumo.confusao.to_numpy().tolist() == [[14, 6], [6, 14]]


def test_media_da_o_mesmo_peso_a_cada_pessoa():
    """Uma pessoa acerta 10 de 10, e a outra, 10 de 20: 75%, e não 20 de 30 (67%)."""
    segunda = criar_previsoes([10], eventos=20).assign(participante="S002")
    previsoes = pd.concat([criar_previsoes([10]), segunda], ignore_index=True)

    assert resultados.resumir(previsoes).media == pytest.approx(0.75)


def test_intervalo_precisa_superar_o_chute_e_nao_so_50():
    """Todos acertam 6 de 10, mas chutar o lado mais comum acertaria 7 de 10."""
    previsoes = criar_previsoes([6] * 5)
    previsoes["verdadeiro"] = (["esquerda"] * 7 + ["direita"] * 3) * 5
    previsoes["previsto"] = (["esquerda"] * 6 + ["direita"] + ["esquerda"] * 3) * 5
    resumo = resultados.resumir(previsoes)

    assert (resumo.media, resumo.acaso) == pytest.approx((0.6, 0.7))
    assert "Não há evidência suficiente" in resultados.concluir(resumo)


def test_referencia_do_acaso_acompanha_o_chute_mas_nao_desce_de_50():
    previsoes = criar_previsoes([6, 6])
    previsoes.loc[previsoes.index % 10 < 4, "verdadeiro"] = "esquerda"
    assert resultados.resumir(previsoes).acaso == pytest.approx(0.7)

    previsoes["chute"] = "direita"
    resumo = resultados.resumir(previsoes)
    assert (resumo.chute, resumo.acaso) == pytest.approx((0.3, 0.5))


@pytest.mark.parametrize(
    ("acertos", "positivo", "preliminar"),
    [
        ([7, 8, 7, 8, 7], True, True),
        ([5, 6, 4, 5, 6], False, True),
        ([2, 3, 2, 3, 2], False, True),  # pior que o acaso também não é evidência
        ([7, 8] * 14 + [7], True, True),  # 29 participantes
        ([7, 8] * 15, True, False),  # 30 participantes
        ([5, 6, 4] * 10, False, False),
    ],
)
def test_conclusao_segue_a_regra(acertos, positivo, preliminar):
    resumo = resultados.resumir(criar_previsoes(acertos))

    relatorio = resultados.montar_resultados(resumo)
    assert ("O modelo distinguiu os dois lados" in relatorio) == positivo
    assert ("Não há evidência suficiente" in relatorio) != positivo
    assert ("Resultado preliminar" in relatorio) == preliminar
    assert f"| Participantes | {len(acertos)} |" in relatorio


def test_figura_mostra_todos_em_ordem():
    acertos = [3, 9, 5] * 36 + [7]
    resumo = resultados.resumir(criar_previsoes(acertos))

    eixo = resultados.desenhar_figura(resumo).axes[0]
    alturas = eixo.collections[0].get_offsets()[:, 1]
    assert alturas.tolist() == pytest.approx([10 * n for n in sorted(acertos)])
    assert len(eixo.get_xticklabels()) == 109


def test_execucao_completa_e_reproduzivel(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(modelo, "carregar_dados", criar_dados)
    monkeypatch.setattr(config, "DIRETORIO_PREVISOES", tmp_path / "previsoes")
    monkeypatch.setattr(config, "RELATORIO_RESULTADOS", tmp_path / "reports/r.md")
    monkeypatch.setattr(config, "FIGURA_RESULTADOS", tmp_path / "reports/f.png")

    def executar():
        assert modelo.main([]) == 0
        arquivos = [arquivo for arquivo in tmp_path.rglob("*") if arquivo.is_file()]
        return {arquivo.name: arquivo.read_bytes() for arquivo in arquivos}

    primeira = executar()
    assert executar() == primeira
    assert sorted(primeira) == ["f.png", "previsoes.parquet", "r.md"]
    tabela = pq.read_table(tmp_path / "previsoes/previsoes.parquet")
    assert tabela.num_rows == 6 * EVENTOS_POR_PESSOA
    assert "O modelo distinguiu" in capsys.readouterr().out
