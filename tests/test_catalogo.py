"""Testes do catálogo, feitos com arquivos EDF+ mínimos criados na hora."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from eeg_imagetica import catalogo, config

EVENTOS = [(0, 4.2, "T0"), (4.2, 4.1, "T1"), (8.3, 1.7, "T2")]
BYTES_DE_ANOTACAO = 200  # por bloco de 1 segundo


def criar_edf(caminho, eventos=EVENTOS, frequencia=160, duracao=10):
    """Escreve um EDF+ com dois canais zerados e as anotações pedidas.

    Um EDF+ tem um cabeçalho de texto, com campos de largura fixa, seguido de blocos
    de dados. Aqui, cada bloco dura 1 segundo e termina com um trecho de anotações.
    """
    canais = ["C3..", "C4..", "EDF Annotations"]
    amostras = [frequencia, frequencia, BYTES_DE_ANOTACAO // 2]
    geral = [
        ("0", 8),  # versão
        ("X X X X", 80),  # paciente
        ("Startdate 12-AUG-2009 X X X", 80),
        ("12.08.09", 8),
        ("16.15.00", 8),
        (256 * (len(canais) + 1), 8),  # tamanho do cabeçalho
        ("EDF+C", 44),
        (duracao, 8),  # quantidade de blocos
        (1, 8),  # duração de cada bloco, em segundos
        (len(canais), 4),
    ]
    por_canal = [
        (canais, 16),
        (["", "", ""], 80),  # sensor
        (["uV", "uV", ""], 8),
        ([-8092, -8092, -1], 8),  # mínimo físico
        ([8092, 8092, 1], 8),  # máximo físico
        ([-8092, -8092, -32768], 8),  # mínimo digital
        ([8092, 8092, 32767], 8),  # máximo digital
        (["", "", ""], 80),  # filtros
        (amostras, 8),
        (["", "", ""], 32),  # reservado
    ]
    campos = geral + [(v, largura) for vs, largura in por_canal for v in vs]
    cabecalho = "".join(str(valor).ljust(largura) for valor, largura in campos)

    blocos = b""
    for segundo in range(duracao):
        anotacoes = f"+{segundo}\x14\x14\x00"
        if segundo == 0:
            for inicio, duracao_evento, codigo in eventos:
                anotacoes += f"+{inicio}\x15{duracao_evento}\x14{codigo}\x14\x00"
        blocos += bytes(2 * 2 * frequencia)  # dois canais, 2 bytes por amostra
        blocos += anotacoes.encode().ljust(BYTES_DE_ANOTACAO, b"\x00")

    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(cabecalho.encode() + blocos)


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
