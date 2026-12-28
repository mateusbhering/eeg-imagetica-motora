"""Testes do pré-processamento, feitos com gravações sintéticas."""

import mne
import numpy as np
import pytest
from edf_sintetico import criar_edf, criar_eventos

from eeg_imagetica import catalogo, config, preprocessamento, qualidade

CANAIS = ("Fc5.", "C3..", "Cz..")
AMOSTRAS = 160 * 125  # 125 s a 160 Hz


def criar_sinal(semente=0):
    gerador = np.random.default_rng(semente)
    return gerador.normal(0, 30, (len(CANAIS), AMOSTRAS)).round()


def gravar(nome, **diferencas):
    """Cria uma gravação boa, como S001R04, exceto pelas diferenças informadas."""
    padrao = {"canais": CANAIS, "duracao": 125}
    padrao |= {"eventos": criar_eventos(), "sinal": criar_sinal()}
    caminho = config.DIRETORIO_DADOS_ORIGINAIS / f"{nome[:4]}/{nome}.edf"
    criar_edf(caminho, **padrao | diferencas)


@pytest.fixture(autouse=True)
def pasta(monkeypatch, tmp_path):
    """Pasta temporária com uma gravação boa do participante S001."""
    monkeypatch.setattr(config, "CANAIS", CANAIS)
    monkeypatch.setattr(config, "DIRETORIO_DADOS_ORIGINAIS", tmp_path / "originais")
    monkeypatch.setattr(config, "DIRETORIO_CATALOGO", tmp_path / "catalogo")
    monkeypatch.setattr(config, "DIRETORIO_QUALIDADE", tmp_path / "qualidade")
    monkeypatch.setattr(config, "DIRETORIO_PREPROCESSADOS", tmp_path / "trechos")
    monkeypatch.setattr(config, "RELATORIO_QUALIDADE", tmp_path / "reports/q.md")
    gravar("S001R04")
    return tmp_path


def executar():
    """Executa as três etapas e devolve o que o passo do modelo vai carregar."""
    assert catalogo.main([]) == 0
    assert qualidade.main([]) == 0
    assert preprocessamento.main([]) == 0
    return preprocessamento.carregar_dados()


def ler_arquivos():
    pasta = config.DIRETORIO_PREPROCESSADOS
    return {arquivo.name: arquivo.read_bytes() for arquivo in pasta.iterdir()}


def test_filtro_mantem_10_hz_e_atenua_60_hz_e_deriva():
    tempo = np.arange(AMOSTRAS) / 160
    dez_hz = 100 * np.sin(2 * np.pi * 10 * tempo)
    sessenta_hz = 100 * np.sin(2 * np.pi * 60 * tempo)
    deriva = 1000 * np.sin(2 * np.pi * 0.05 * tempo)
    gravar("S001R04", sinal=np.array([dez_hz, sessenta_hz, deriva]).round())

    X, _, _ = executar()
    maximos = np.abs(X).max(axis=(0, 2))
    assert maximos[0] == pytest.approx(100, rel=0.02)
    assert maximos[1] < 2
    assert maximos[2] < 2


def test_marcador_cai_na_amostra_certa():
    """O evento 2 começa em 4,2 s, e o trecho, em 4,7 s. O pico fica em 5,7 s."""
    sinal = criar_sinal()
    sinal[1, round(5.7 * 160)] = 5000
    gravar("S001R04", sinal=sinal)

    X, _, _ = executar()
    assert X[0, 1].argmax() == 160


def test_filtra_a_gravacao_inteira_antes_de_recortar():
    """O trecho do evento 2 vai de 4,7 s (amostra 752) a 7,7 s (1232, que não entra)."""
    X, _, _ = executar()

    filtrado = mne.filter.filter_data(criar_sinal(), 160, 8, 30)
    assert X.shape == (15, len(CANAIS), 480)
    assert X.dtype == np.float32
    np.testing.assert_allclose(X[0], filtrado[:, 752:1232], atol=1e-3)


def test_cada_trecho_vem_da_sua_propria_gravacao():
    """Cada gravação tem um sinal diferente, para que uma troca seja percebida."""
    nomes = ["S001R04", "S001R08", "S002R04", "S002R08"]
    for semente, nome in enumerate(nomes):
        gravar(nome, sinal=criar_sinal(semente))

    X, _, _ = executar()
    for semente in range(len(nomes)):
        filtrado = mne.filter.filter_data(criar_sinal(semente), 160, 8, 30)
        primeiro = X[15 * semente]  # cada gravação tem 15 eventos
        np.testing.assert_allclose(primeiro, filtrado[:, 752:1232], atol=1e-3)


def test_identificacao_sem_gravacao_excluida_nem_evento_descartado():
    eventos = criar_eventos()
    eventos[1][1] = 1.0  # evento 2, curto demais
    gravar("S001R04", eventos=eventos)
    gravar("S001R08", canais=("X1", *CANAIS[1:]))  # canal errado: gravação excluída
    gravar("S001R12")

    X, y, grupos = executar()
    with np.load(config.DIRETORIO_PREPROCESSADOS / "S001.npz") as dados:
        assert dados["gravacao"].tolist() == ["R04"] * 14 + ["R12"] * 15
        assert dados["ordem"].tolist() == [*range(4, 31, 2), *range(2, 31, 2)]
        assert dados["canais"].tolist() == ["FC5", "C3", "Cz"]
    assert len(X) == 29
    # Os eventos se alternam a partir da direita; o primeiro da R04 foi descartado.
    assert (
        y.tolist()
        == (["direita", "esquerda"] * 8)[1:15] + (["direita", "esquerda"] * 8)[:15]
    )
    assert set(grupos) == {"S001"}


def test_ordem_e_independencia_entre_participantes():
    X_sozinho, _, _ = executar()
    sozinho = ler_arquivos()

    gravar("S002R04", sinal=criar_sinal() * 3)
    X, _, grupos = executar()
    assert grupos.tolist() == ["S001"] * 15 + ["S002"] * 15
    np.testing.assert_array_equal(X[:15], X_sozinho)
    assert ler_arquivos()["S001.npz"] == sozinho["S001.npz"]

    # Um participante que deixa de ser incluído não pode sobrar na pasta.
    gravar("S002R04", canais=("X1", *CANAIS[1:]))
    executar()
    assert ler_arquivos() == sozinho


def test_qualidade_ausente_ou_desatualizada_e_recusada(capsys):
    assert catalogo.main([]) == 0
    assert preprocessamento.main([]) == 1
    assert "python -m eeg_imagetica.qualidade" in capsys.readouterr().err

    assert qualidade.main([]) == 0
    eventos = criar_eventos()
    eventos[1][1] = 1.0
    gravar("S001R04", eventos=eventos)
    assert preprocessamento.main([]) == 1
    assert "python -m eeg_imagetica.catalogo" in capsys.readouterr().err

    assert catalogo.main([]) == 0
    assert preprocessamento.main([]) == 1
    assert "python -m eeg_imagetica.qualidade" in capsys.readouterr().err
    with pytest.raises(preprocessamento.ErroPreprocessamento, match="Execute antes"):
        preprocessamento.carregar_dados()


def test_falha_no_meio_preserva_os_arquivos_anteriores(monkeypatch, pasta):
    executar()
    anterior = ler_arquivos()
    gravar("S002R04")
    assert catalogo.main([]) == qualidade.main([]) == 0
    salvar = np.savez

    def falhar_no_segundo(arquivo, **dados):
        if arquivo.name == "S002.npz":
            raise OSError("disco cheio")
        salvar(arquivo, **dados)

    monkeypatch.setattr(np, "savez", falhar_no_segundo)

    assert preprocessamento.main([]) == 1
    assert ler_arquivos() == anterior
    assert not list(pasta.glob(".trechos-*"))
