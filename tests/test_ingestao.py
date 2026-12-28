"""Testes da ingestão, feitos com um servidor local: não usam a internet."""

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from eeg_imagetica import config, ingestao

CAMINHOS = ["S001/S001R04.edf", "S001/S001R08.edf", "S001/S001R12.edf"]
CAMINHO = CAMINHOS[0]


class ServidorFalso:
    """Imita a PhysioNet: guarda os arquivos na memória e anota os pedidos."""

    def __init__(self):
        self.arquivos = {caminho: f"EEG {caminho}".encode() for caminho in CAMINHOS}
        self.hashes = {
            caminho: hashlib.sha256(conteudo).hexdigest()
            for caminho, conteudo in self.arquivos.items()
        }
        self.pedidos = []
        # Problemas das próximas respostas: um código HTTP ou "incompleta".
        self.problemas = []

    def responder(self, pedido):
        caminho = pedido.path.removeprefix("/")
        if caminho == "SHA256SUMS.txt":
            linhas = [f"{valor} {nome}\n" for nome, valor in self.hashes.items()]
            conteudo = "".join(linhas).encode()
            problema = None
        else:
            self.pedidos.append(caminho)
            conteudo = self.arquivos[caminho]
            problema = self.problemas.pop(0) if self.problemas else None

        pedido.send_response(problema if isinstance(problema, int) else 200)
        pedido.send_header("Content-Length", str(len(conteudo)))
        pedido.end_headers()
        pedido.wfile.write(conteudo[:3] if problema == "incompleta" else conteudo)


@pytest.fixture
def servidor(monkeypatch, tmp_path):
    falso = ServidorFalso()

    class Tratador(BaseHTTPRequestHandler):
        def do_GET(self):
            falso.responder(self)

        def log_message(self, *args):
            """Não mostra os pedidos na saída dos testes."""

    with ThreadingHTTPServer(("127.0.0.1", 0), Tratador) as http:
        url = f"http://127.0.0.1:{http.server_port}"
        monkeypatch.setattr(ingestao, "URL_ARQUIVOS", url)
        monkeypatch.setattr(ingestao, "URL_HASHES", f"{url}/SHA256SUMS.txt")
        monkeypatch.setattr(ingestao, "PAUSA_ENTRE_TENTATIVAS_S", 0)
        monkeypatch.setattr(config, "DIRETORIO_DADOS_ORIGINAIS", tmp_path)
        Thread(target=http.serve_forever, args=(0.01,), daemon=True).start()
        yield falso
        http.shutdown()


def executar():
    return ingestao.main(["--participantes", "1"])


def arquivos_em(diretorio):
    return sorted(
        item.relative_to(diretorio).as_posix()
        for item in diretorio.rglob("*")
        if item.is_file()
    )


def test_le_a_lista_de_hashes():
    texto = f"{'a' * 64} S001/S001R04.edf\n{'b' * 64} RECORDS\n"

    assert ingestao.ler_hashes(texto) == {
        "S001/S001R04.edf": "a" * 64,
        "RECORDS": "b" * 64,
    }


def test_lista_de_hashes_invalida_gera_erro():
    with pytest.raises(ingestao.ErroIngestao, match="linha inválida"):
        ingestao.ler_hashes("<html>Site em manutenção</html>")


def test_lista_de_hashes_ilegivel_gera_erro_claro(monkeypatch, capsys):
    monkeypatch.setattr(ingestao, "baixar", lambda url: b"\xff\xfe")

    assert executar() == 1
    assert "lista de hashes ilegível" in capsys.readouterr().err


def test_baixa_as_tres_gravacoes_do_participante(servidor, tmp_path):
    assert executar() == 0
    assert arquivos_em(tmp_path) == CAMINHOS
    for caminho in CAMINHOS:
        assert (tmp_path / caminho).read_bytes() == servidor.arquivos[caminho]


def test_arquivo_integro_nao_e_baixado_de_novo(servidor, capsys):
    executar()
    servidor.pedidos.clear()

    assert executar() == 0
    assert servidor.pedidos == []
    assert "Baixados: 0 | Já existentes: 3 | Falhas: 0" in capsys.readouterr().out


def test_arquivo_corrompido_e_substituido(servidor, tmp_path):
    executar()
    servidor.pedidos.clear()
    (tmp_path / CAMINHO).write_bytes(b"corrompido")

    assert executar() == 0
    assert servidor.pedidos == [CAMINHO]
    assert (tmp_path / CAMINHO).read_bytes() == servidor.arquivos[CAMINHO]


@pytest.mark.parametrize("havia_corrompido", [False, True])
def test_hash_errado_falha_sem_deixar_arquivo(
    servidor, tmp_path, capsys, havia_corrompido
):
    if havia_corrompido:
        (tmp_path / CAMINHO).parent.mkdir()
        (tmp_path / CAMINHO).write_bytes(b"corrompido")
    servidor.arquivos[CAMINHO] = b"alterado no servidor"

    assert executar() == 1
    assert arquivos_em(tmp_path) == CAMINHOS[1:]
    assert f"{CAMINHO}: SHA256 diferente" in capsys.readouterr().err


def gravar_pela_metade(caminho, conteudo):
    """Imita um disco que enche no meio da gravação."""
    with caminho.open("wb") as arquivo:
        arquivo.write(conteudo[: len(conteudo) // 2])
    raise OSError("disco cheio")


def test_falha_na_gravacao_nao_deixa_arquivo(servidor, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "write_bytes", gravar_pela_metade)

    assert executar() == 1
    assert arquivos_em(tmp_path) == []


def test_execucoes_simultaneas_nao_misturam_arquivos(servidor, tmp_path, monkeypatch):
    """A segunda execução falha entre a gravação e a renomeação da primeira."""
    gravar = Path.write_bytes

    def gravar_e_sofrer_interferencia(caminho, conteudo):
        gravar(caminho, conteudo)
        monkeypatch.setattr(Path, "write_bytes", gravar_pela_metade)
        monkeypatch.setattr("os.getpid", lambda: -1)  # simula outro processo
        with pytest.raises(OSError, match="disco cheio"):
            ingestao.obter_arquivo(CAMINHO, servidor.hashes, tmp_path)

    monkeypatch.setattr(Path, "write_bytes", gravar_e_sofrer_interferencia)

    assert ingestao.obter_arquivo(CAMINHO, servidor.hashes, tmp_path)
    assert (tmp_path / CAMINHO).read_bytes() == servidor.arquivos[CAMINHO]
    assert arquivos_em(tmp_path) == [CAMINHO]


def test_arquivo_ausente_da_lista_falha(servidor, tmp_path, capsys):
    del servidor.hashes[CAMINHO]

    assert executar() == 1
    assert arquivos_em(tmp_path) == CAMINHOS[1:]
    assert f"{CAMINHO}: ausente da lista" in capsys.readouterr().err


@pytest.mark.parametrize("problema", [503, "incompleta"])
def test_falha_passageira_e_tentada_de_novo(servidor, problema):
    servidor.problemas = [problema]
    url = f"{ingestao.URL_ARQUIVOS}/{CAMINHO}"

    assert ingestao.baixar(url) == servidor.arquivos[CAMINHO]
    assert servidor.pedidos == [CAMINHO, CAMINHO]


@pytest.mark.parametrize(("codigo", "pedidos"), [(503, 3), (404, 1)])
def test_desiste_depois_de_poucas_tentativas(servidor, codigo, pedidos):
    servidor.problemas = [codigo] * 10

    with pytest.raises(ingestao.ErroIngestao, match=str(codigo)):
        ingestao.baixar(f"{ingestao.URL_ARQUIVOS}/{CAMINHO}")
    assert len(servidor.pedidos) == pedidos


@pytest.mark.parametrize("valor", ["0", "110", "-1", "dez"])
def test_numero_de_participantes_invalido_e_recusado(valor):
    with pytest.raises(SystemExit) as saida:
        ingestao.main([f"--participantes={valor}"])
    assert saida.value.code == 2
