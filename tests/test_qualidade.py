"""Testes da avaliação de qualidade, feitos com gravações sintéticas.

Cada teste parte de gravações sem problemas, insere um defeito na R08 e confere a lista
completa de problemas. Assim, tanto uma regra que falha quanto um alarme falso aparecem.
"""

from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import pytest
from edf_sintetico import criar_edf

from eeg_imagetica import catalogo, config, qualidade

CANAIS = tuple(f"C{numero}" for numero in range(1, 11))
FREQUENCIA = 160
DURACAO = 125
AMOSTRAS = FREQUENCIA * DURACAO  # 20.000

AVISO, DESCARTA, EXCLUI = qualidade.AVISO, qualidade.DESCARTA, qualidade.EXCLUI


def criar_eventos():
    """Alterna 15 repousos com 15 eventos de imaginação, como nas gravações reais.

    O evento de ordem 2 (direita) vai de 4,2 a 8,3 s, com janela de 4,7 a 7,7 s. O de
    ordem 4 (esquerda) vai de 12,5 a 16,6 s, com janela de 13 a 16 s.
    """
    eventos = []
    for i in range(15):
        inicio = i * 8.3
        eventos.append([round(inicio, 1), 4.2, "T0"])
        eventos.append([round(inicio + 4.2, 1), 4.1, "T1" if i % 2 else "T2"])
    return eventos


def criar_sinal():
    """Ruído com amplitude parecida com a do EEG, igual em todas as execuções."""
    gerador = np.random.default_rng(0)
    return gerador.normal(0, 30, (len(CANAIS), AMOSTRAS)).round()


@pytest.fixture
def pasta(monkeypatch, tmp_path):
    """Pasta temporária com um participante cujas três gravações são boas."""
    monkeypatch.setattr(config, "CANAIS", CANAIS)
    monkeypatch.setattr(config, "DIRETORIO_DADOS_ORIGINAIS", tmp_path / "originais")
    monkeypatch.setattr(config, "DIRETORIO_CATALOGO", tmp_path / "catalogo")
    monkeypatch.setattr(config, "DIRETORIO_QUALIDADE", tmp_path / "qualidade")
    monkeypatch.setattr(config, "RELATORIO_QUALIDADE", tmp_path / "reports/q.md")
    for gravacao in config.GRAVACOES:
        gravar(tmp_path, gravacao)
    return tmp_path


def gravar(pasta, gravacao="R08", **diferencas):
    """Cria uma gravação boa, exceto pelas diferenças informadas."""
    padrao = {"canais": CANAIS, "duracao": DURACAO}
    padrao |= {"eventos": criar_eventos(), "sinal": criar_sinal()}
    caminho = pasta / f"originais/S001/S001{gravacao}.edf"
    criar_edf(caminho, **padrao | diferencas)


def avaliar():
    """Executa catálogo e qualidade; devolve os problemas e a decisão da R08."""
    assert catalogo.main([]) == 0
    assert qualidade.main([]) == 0
    problemas = pq.read_table(config.DIRETORIO_QUALIDADE / "problemas.parquet")
    decisoes = pq.read_table(config.DIRETORIO_QUALIDADE / "decisoes.parquet")
    r04, r08, r12 = decisoes.to_pylist()
    # O defeito da R08 não pode afetar as outras gravações.
    assert r04["decisao"] == r12["decisao"] == "incluir"
    assert {p["gravacao"] for p in problemas.to_pylist()} <= {"R08"}
    return problemas.to_pylist(), r08


def resumir(problemas):
    return [(p["tipo"], p["efeito"], p["canal"], p["evento"]) for p in problemas]


def ler_relatorio():
    return config.RELATORIO_QUALIDADE.read_text(encoding="utf-8")


def test_gravacoes_boas_nao_geram_problemas(pasta):
    problemas, decisao = avaliar()

    assert problemas == []
    assert (decisao["decisao"], decisao["motivo"]) == ("incluir", "")
    assert (decisao["uteis_esquerda"], decisao["uteis_direita"]) == (7, 8)
    assert "Nenhum problema foi encontrado." in ler_relatorio()
    assert "Nenhuma gravação foi excluída." in ler_relatorio()


# --- Metadados ---


def test_frequencia_diferente_exclui(pasta):
    gravar(pasta, frequencia=128, sinal=criar_sinal()[:, : 128 * DURACAO])

    problemas, decisao = avaliar()
    assert resumir(problemas) == [("frequencia", EXCLUI, None, None)]
    assert decisao["decisao"] == "excluir"
    assert decisao["motivo"] == "Frequência de amostragem: 128 Hz, com limite de 160"


@pytest.mark.parametrize(
    "canais",
    [CANAIS[:-1], ("X1", *CANAIS[1:]), ("C2", "C1", *CANAIS[2:])],
    ids=["faltando", "nome diferente", "ordem trocada"],
)
def test_canais_diferentes_excluem(pasta, canais):
    gravar(pasta, canais=canais, sinal=criar_sinal()[: len(canais)])

    problemas, decisao = avaliar()
    assert resumir(problemas) == [("canais", EXCLUI, None, None)]
    assert decisao["decisao"] == "excluir"


@pytest.mark.parametrize(("duracao", "limite"), [(119, 120), (131, 130)])
def test_duracao_fora_do_esperado_gera_aviso(pasta, duracao, limite):
    sinal = np.hstack([criar_sinal(), criar_sinal()])[:, : duracao * FREQUENCIA]
    gravar(pasta, duracao=duracao, sinal=sinal, eventos=criar_eventos()[:28])

    problemas, decisao = avaliar()
    assert resumir(problemas) == [("duracao", AVISO, None, None)]
    assert (problemas[0]["valor"], problemas[0]["limite"]) == (duracao, limite)
    assert decisao["decisao"] == "incluir"


# --- Eventos ---


def test_quantidade_de_eventos_informa_o_lado(pasta):
    eventos = criar_eventos()
    eventos[3][2] = "T2"  # ficam 6 da esquerda e 9 da direita
    gravar(pasta, eventos=eventos)

    problemas, decisao = avaliar()
    assert resumir(problemas) == [("quantidade_de_eventos", AVISO, None, None)] * 2
    assert [(p["detalhe"], p["valor"], p["limite"]) for p in problemas] == [
        ("esquerda", 6, 7),
        ("direita", 9, 8),
    ]
    assert decisao["decisao"] == "incluir"

    relatorio = ler_relatorio()
    for p in problemas:
        assert f"| {p['detalhe']} | {p['valor']:g} eventos |" in relatorio


@pytest.mark.parametrize(
    ("posicao", "nova_duracao", "descartados"),
    [
        (1, 3.4, [2]),  # evento curto
        (1, 3.5, []),  # a janela cabe exatamente
        (0, 4.5, []),  # o repouso invade o evento 2, mas não a janela dele
        (0, 5.0, [2]),  # o repouso invade a janela
        (0, 13.5, [4, 2]),  # o repouso invade também a janela de um evento distante
    ],
)
def test_janela_invalida_por_duracao_ou_sobreposicao(
    pasta, posicao, nova_duracao, descartados
):
    eventos = criar_eventos()
    eventos[posicao][1] = nova_duracao
    gravar(pasta, eventos=eventos)

    problemas, decisao = avaliar()
    esperados = [("janela_invalida", DESCARTA, None, n) for n in descartados]
    assert resumir(problemas) == esperados
    uteis = decisao["uteis_esquerda"] + decisao["uteis_direita"]
    assert uteis == 15 - len(descartados)


@pytest.mark.parametrize(("duracao", "descartados"), [(124, []), (123, [30])])
def test_janela_que_passa_do_fim(pasta, duracao, descartados):
    """O último evento termina em 124,5 s, e a sua janela, em 123,9 s."""
    gravar(pasta, duracao=duracao)

    problemas, _ = avaliar()
    assert [p["evento"] for p in problemas] == descartados


@pytest.mark.parametrize(
    ("codigo", "lado", "encurtados", "decisao_esperada"),
    [
        ("T1", "esquerda", 3, "incluir"),
        ("T1", "esquerda", 4, "excluir"),
        ("T2", "direita", 4, "incluir"),
        ("T2", "direita", 5, "excluir"),
    ],
)
def test_minimo_de_eventos_uteis_de_cada_lado(
    pasta, codigo, lado, encurtados, decisao_esperada
):
    """São 7 eventos da esquerda e 8 da direita; é preciso que restem 4."""
    eventos = criar_eventos()
    for evento in [evento for evento in eventos if evento[2] == codigo][:encurtados]:
        evento[1] = 1.0
    gravar(pasta, eventos=eventos)

    _, decisao = avaliar()
    assert decisao["decisao"] == decisao_esperada
    assert (lado in decisao["motivo"]) == (decisao_esperada == "excluir")


# --- Sinal ---


@pytest.mark.parametrize(
    ("canais_parados", "decisao_esperada"), [([2], "incluir"), ([2, 3], "excluir")]
)
def test_canais_sem_sinal(pasta, canais_parados, decisao_esperada):
    """Um canal é 10% do total, dentro do limite; dois passam dele."""
    sinal = criar_sinal()
    sinal[canais_parados] = 7  # constante, mas diferente de zero
    gravar(pasta, sinal=sinal)

    problemas, decisao = avaliar()
    sem_sinal = [p["canal"] for p in problemas if p["tipo"] == "canal_sem_sinal"]
    assert sem_sinal == [CANAIS[i] for i in canais_parados]
    assert decisao["decisao"] == decisao_esperada


@pytest.mark.parametrize(("amostras", "sem_sinal"), [(9_999, False), (10_000, True)])
def test_canal_parado_em_metade_da_gravacao(pasta, amostras, sem_sinal):
    """Uma parada geral no meio da parada do canal não pode alterar a conta."""
    sinal = criar_sinal()
    sinal[2, :amostras] = 400
    sinal[:, 1000:1080] = 400  # de 6,25 a 6,75 s, na janela do evento 2
    gravar(pasta, sinal=sinal)

    problemas, _ = avaliar()
    tipos = [(p["tipo"], p["canal"]) for p in problemas]
    assert (("canal_sem_sinal", "C3") in tipos) == sem_sinal
    assert (("trecho_parado", "C3") in tipos) != sem_sinal


@pytest.mark.parametrize(
    ("linhas", "inicio", "amostras", "esperados"),
    [
        (slice(None), 960, 40, [("trecho_parado", DESCARTA, "todos", 2)]),
        (slice(None), 960, 39, []),  # 0,24 s: curto demais
        (slice(None), 0, 40, [("trecho_parado", AVISO, "todos", None)]),  # no repouso
        (slice(None), -80, 80, [("trecho_parado", AVISO, "todos", None)]),  # no fim
        (4, 960, 40, [("trecho_parado", AVISO, "C5", None)]),
    ],
)
def test_trecho_parado(pasta, linhas, inicio, amostras, esperados):
    """A amostra 960 corresponde a 6 s, dentro da janela do evento 2."""
    sinal = criar_sinal()
    sinal[linhas, inicio : inicio + amostras or None] = 300
    gravar(pasta, sinal=sinal)

    problemas, decisao = avaliar()
    assert resumir(problemas) == esperados
    descartou = any(efeito == DESCARTA for _, efeito, _, _ in esperados)
    assert decisao["uteis_direita"] == (7 if descartou else 8)


@pytest.mark.parametrize(("variacao", "quantidade"), [(1000, 0), (1001, 1)])
def test_amplitude_extrema(pasta, variacao, quantidade):
    """Sem arredondar, a conversão de -15 e -1015 resulta em 1000,0000000000001."""
    sinal = criar_sinal()
    sinal[0, 960:1120] = -15  # o segundo que começa em 6 s
    sinal[0, 960:1120:20] = -15 - variacao  # evita um trecho parado
    gravar(pasta, sinal=sinal)

    problemas, decisao = avaliar()
    assert resumir(problemas) == [("amplitude_extrema", AVISO, "C1", None)] * quantidade
    assert [p["inicio_s"] for p in problemas] == [6] * quantidade
    assert decisao["decisao"] == "incluir"


def test_canal_destoante_para_mais_e_para_menos(pasta):
    sinal = criar_sinal()
    sinal[0] = (sinal[0] * 6).clip(-450, 450)
    sinal[1] = (sinal[1] / 6).round()
    sinal[2] = sinal[2] * 3  # diferente, mas dentro do limite
    gravar(pasta, sinal=sinal)

    problemas, _ = avaliar()
    assert resumir(problemas) == [
        ("canal_destoante", AVISO, "C1", None),
        ("canal_destoante", AVISO, "C2", None),
    ]


def test_deriva_lenta_nao_e_confundida_com_ruido(pasta):
    """O nível do sinal sobe 1200 µV, mas aos poucos, ao longo da gravação."""
    gravar(pasta, sinal=criar_sinal() + np.linspace(0, 1200, AMOSTRAS).round())

    problemas, _ = avaliar()
    assert problemas == []


# --- Relatório e execução ---


def test_totais_do_relatorio(pasta):
    """Os eventos da gravação excluída não contam como utilizáveis."""
    gravar(pasta, canais=("X1", *CANAIS[1:]))
    eventos = criar_eventos()
    eventos[1][1] = eventos[5][1] = 1.0  # dois eventos da direita
    gravar(pasta, "R04", eventos=eventos)
    (pasta / "originais/S001/S001R12.edf").unlink()
    assert catalogo.main([]) == qualidade.main([]) == 0

    relatorio = ler_relatorio()
    for linha in [
        "- Participantes avaliados: 1",
        "- Gravações avaliadas: 2 (incluídas: 1, excluídas: 1)",
        "- Gravações ausentes: S001R12",
        "- Eventos de imaginação utilizáveis: 7 da mão esquerda e 6 da direita",
        "- Problemas registrados: 3 (descarta o evento: 2, exclui a gravação: 1)",
        "| S001 | Janela inválida | descarta o evento | R04 "
        "| evento 2 da R04: evento curto, evento 6 da R04: evento curto | 1 s |",
    ]:
        assert linha in relatorio
    assert "- S001R08: Canais diferentes dos esperados" in relatorio


def test_repetir_produz_resultados_identicos(pasta):
    def ler_resultados():
        arquivos = [*config.DIRETORIO_QUALIDADE.iterdir(), config.RELATORIO_QUALIDADE]
        return {arquivo.name: arquivo.read_bytes() for arquivo in arquivos}

    gravar(pasta, duracao=123)
    avaliar()
    primeira = ler_resultados()

    avaliar()
    assert ler_resultados() == primeira
    assert str(pasta) not in ler_relatorio()


@pytest.mark.parametrize("mudanca", ["sem catálogo", "novo", "amostras", "anotações"])
def test_catalogo_ausente_ou_desatualizado_e_recusado(pasta, capsys, mudanca):
    if mudanca != "sem catálogo":
        gravar(pasta, duracao=120)
        assert catalogo.main([]) == 0
    if mudanca == "novo":
        criar_edf(pasta / "originais/S002/S002R04.edf")
    elif mudanca == "amostras":  # 128 Hz × 150 s tem o mesmo total que 160 Hz × 120 s
        sinal = criar_sinal()[:, : 128 * 150]
        gravar(pasta, frequencia=128, duracao=150, sinal=sinal)
    elif mudanca == "anotações":
        gravar(pasta, duracao=120, eventos=criar_eventos()[:-1])

    assert qualidade.main([]) == 1
    assert "python -m eeg_imagetica.catalogo" in capsys.readouterr().err
    assert not config.DIRETORIO_QUALIDADE.exists()


def test_falha_ao_salvar_o_relatorio_e_avisada(pasta, monkeypatch, capsys):
    avaliar()
    anterior = ler_relatorio()
    gravar(pasta, duracao=123)
    assert catalogo.main([]) == 0

    def falhar(*args):
        raise OSError("sem permissão")

    monkeypatch.setattr(Path, "replace", falhar)

    assert qualidade.main([]) == 1
    erro = capsys.readouterr().err
    assert "podem estar diferentes; execute de novo" in erro
    assert ler_relatorio() == anterior
    assert [item.name for item in (pasta / "reports").iterdir()] == ["q.md"]
