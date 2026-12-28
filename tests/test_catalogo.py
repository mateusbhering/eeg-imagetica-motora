"""Testes do catálogo, feitos com arquivos EDF+ mínimos criados na hora."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from edf_sintetico import EVENTOS, criar_edf

from eeg_imagetica import catalogo, config


@pytest.fixture
def pastas(monkeypatch, tmp_path):
    """Pastas de origem e destino, com as três gravações de um participante."""
    origem, destino = tmp_path / "originais", tmp_path / "catalogo"
    monkeypatch.setattr(config, "DIRETORIO_DADOS_ORIGINAIS", origem)
    monkeypatch.setattr(config, "DIRETORIO_CATALOGO", destino)
    for gravacao in config.GRAVACOES:
        criar_edf(origem / f"S001/S001{gravacao}.edf")
    return origem, destino


def ler_tabela(destino, nome):
    return pq.read_table(destino / f"{nome}.parquet")


def ler_bytes(destino):
    return {arquivo.name: arquivo.read_bytes() for arquivo in destino.iterdir()}


def test_tabela_de_gravacoes(pastas):
    _, destino = pastas

    assert catalogo.main([]) == 0
    tabela = ler_tabela(destino, "gravacoes")
    assert tabela.schema.equals(catalogo.ESQUEMA_GRAVACOES)
    assert tabela["gravacao"].to_pylist() == ["R04", "R08", "R12"]
    assert tabela.to_pylist()[0] == {
        "participante": "S001",
        "gravacao": "R04",
        "caminho": "S001/S001R04.edf",
        "frequencia_hz": 160.0,
        "canais_eeg": 2,
        "amostras": 1600,
        "duracao_s": 10.0,
    }


def test_tabela_de_eventos(pastas):
    _, destino = pastas

    assert catalogo.main([]) == 0
    tabela = ler_tabela(destino, "eventos")
    assert tabela.schema.equals(catalogo.ESQUEMA_EVENTOS)
    assert tabela.num_rows == 9
    chave = {"participante": "S001", "gravacao": "R04"}
    esperados = [
        (1, "T0", "repouso", 0.0, 4.2),
        (2, "T1", "esquerda", 4.2, 4.1),
        (3, "T2", "direita", 8.3, 1.7),
    ]
    colunas = ["ordem", "codigo", "rotulo", "inicio_s", "duracao_s"]
    assert tabela.to_pylist()[:3] == [
        chave | dict(zip(colunas, valores, strict=True)) for valores in esperados
    ]
    # Cada evento continua ligado à sua gravação.
    gravacoes = [gravacao for gravacao in config.GRAVACOES for _ in EVENTOS]
    assert tabela["gravacao"].to_pylist() == gravacoes


def test_tempos_nao_sao_arredondados(pastas):
    origem, destino = pastas
    criar_edf(origem / "S001/S001R04.edf", [(1.234567, 4.123456, "T1")])

    assert catalogo.main([]) == 0
    evento = ler_tabela(destino, "eventos").to_pylist()[0]
    assert (evento["inicio_s"], evento["duracao_s"]) == (1.234567, 4.123456)


def test_eventos_no_fim_da_gravacao_nao_sao_cortados(pastas):
    """O MNE recortaria estes três eventos se fossem lidos junto com o sinal."""
    origem, destino = pastas
    ultima_amostra = 10 - 1 / 160
    eventos = [(8.3, 4.2, "T1"), (ultima_amostra, 4.1, "T2"), (10.5, 4.1, "T0")]
    criar_edf(origem / "S001/S001R04.edf", eventos)

    assert catalogo.main([]) == 0
    linhas = ler_tabela(destino, "eventos").to_pylist()[:3]
    lidos = [(e["inicio_s"], e["duracao_s"], e["codigo"]) for e in linhas]
    assert lidos == eventos


def test_gravacao_fora_do_padrao_e_catalogada_como_esta(pastas):
    origem, destino = pastas
    criar_edf(origem / "S001/S001R08.edf", EVENTOS[:1], frequencia=128, duracao=5)

    assert catalogo.main([]) == 0
    linha = ler_tabela(destino, "gravacoes").to_pylist()[1]
    assert (linha["frequencia_hz"], linha["amostras"]) == (128.0, 640)
    assert linha["duracao_s"] == 5.0


def test_repetir_produz_arquivos_identicos(pastas, tmp_path):
    _, destino = pastas
    catalogo.main([])
    primeira = ler_bytes(destino)

    assert catalogo.main([]) == 0
    assert ler_bytes(destino) == primeira
    assert sorted(item.name for item in tmp_path.iterdir()) == ["catalogo", "originais"]


def test_sem_gravacoes_indica_a_ingestao(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(config, "DIRETORIO_DADOS_ORIGINAIS", tmp_path / "vazia")
    monkeypatch.setattr(config, "DIRETORIO_CATALOGO", tmp_path / "catalogo")

    assert catalogo.main([]) == 1
    assert "python -m eeg_imagetica.ingestao" in capsys.readouterr().err
    assert not (tmp_path / "catalogo").exists()


def test_avisa_sobre_gravacao_ausente_estranha_ou_sem_eventos(pastas, capsys):
    origem, destino = pastas
    (origem / "S001/S001R12.edf").unlink()
    criar_edf(origem / "S001/S001R03.edf")
    criar_edf(origem / "S001/S001R08.edf", eventos=[])

    assert catalogo.main([]) == 0
    avisos = capsys.readouterr().err
    assert "S001/S001R12.edf não foi encontrado" in avisos
    assert "S001/S001R03.edf não faz parte do projeto" in avisos
    assert "S001/S001R08.edf não tem nenhum evento" in avisos
    assert ler_tabela(destino, "gravacoes")["gravacao"].to_pylist() == ["R04", "R08"]


@pytest.mark.parametrize("defeito", ["vazio", "incompleto", "codigo"])
def test_arquivo_com_defeito_e_apontado_e_preserva_o_catalogo(pastas, capsys, defeito):
    origem, destino = pastas
    catalogo.main([])
    anterior = ler_bytes(destino)
    arquivo = origem / "S001/S001R08.edf"
    if defeito == "vazio":
        arquivo.write_bytes(b"")
    elif defeito == "incompleto":
        arquivo.write_bytes(arquivo.read_bytes()[:-2000])
    else:
        criar_edf(arquivo, [(0, 4.2, "T9")])

    assert catalogo.main([]) == 1
    assert "S001/S001R08.edf" in capsys.readouterr().err
    assert ler_bytes(destino) == anterior


def test_falha_na_segunda_tabela_preserva_o_par_anterior(pastas, monkeypatch, tmp_path):
    origem, destino = pastas
    catalogo.main([])
    anterior = ler_bytes(destino)
    criar_edf(origem / "S002/S002R04.edf")
    gravar = pq.write_table

    def falhar_nos_eventos(tabela: pa.Table, caminho):
        if caminho.name == "eventos.parquet":
            raise OSError("disco cheio")
        gravar(tabela, caminho)

    monkeypatch.setattr(pq, "write_table", falhar_nos_eventos)

    assert catalogo.main([]) == 1
    assert ler_bytes(destino) == anterior
    assert sorted(item.name for item in tmp_path.iterdir()) == ["catalogo", "originais"]


def test_falha_na_troca_das_pastas_restaura_o_catalogo(pastas, monkeypatch, tmp_path):
    _, destino = pastas
    catalogo.main([])
    anterior = ler_bytes(destino)
    renomear = Path.rename

    def falhar_ao_publicar(origem, alvo):
        if origem.name == "nova":
            raise OSError("sem permissão")
        return renomear(origem, alvo)

    monkeypatch.setattr(Path, "rename", falhar_ao_publicar)

    assert catalogo.main([]) == 1
    assert ler_bytes(destino) == anterior
    assert sorted(item.name for item in tmp_path.iterdir()) == ["catalogo", "originais"]
