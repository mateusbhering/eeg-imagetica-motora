"""Baixa as gravações usadas no projeto e confere cada uma pelo SHA256 oficial.

Uso, com o ambiente virtual ativado:

    python -m eeg_imagetica.ingestao                     # participantes S001 a S010
    python -m eeg_imagetica.ingestao --participantes 109

Pode ser executado várias vezes: só baixa o que falta ou está corrompido.
"""

import argparse
import hashlib
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from eeg_imagetica import config

# Os arquivos vêm do espelho público oficial, e os hashes, do site da PhysioNet:
# assim, um problema no espelho não afeta também a lista usada para conferi-lo.
URL_ARQUIVOS = "https://physionet-open.s3.amazonaws.com/eegmmidb/1.0.0"
URL_HASHES = "https://physionet.org/files/eegmmidb/1.0.0/SHA256SUMS.txt"

PARTICIPANTES_PADRAO = 10
DOWNLOADS_SIMULTANEOS = 5
TENTATIVAS = 3
PAUSA_ENTRE_TENTATIVAS_S = 2

# Tempo máximo sem resposta do servidor, e não a duração total do download.
TEMPO_LIMITE_S = 30


class ErroIngestao(Exception):
    """Falha que impede obter um arquivo íntegro."""


def listar_arquivos(participantes: int) -> list[str]:
    """Monta os caminhos usados na base, como "S001/S001R04.edf"."""
    return [
        f"S{numero:03d}/S{numero:03d}{gravacao}.edf"
        for numero in range(1, participantes + 1)
        for gravacao in config.GRAVACOES
    ]


def baixar(url: str) -> bytes:
    """Baixa o conteúdo de uma URL e tenta de novo se a falha for passageira."""
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            with urlopen(url, timeout=TEMPO_LIMITE_S) as resposta:
                # Sem limite de tamanho, read() gera erro se a resposta vier incompleta.
                return resposta.read()
        except (OSError, HTTPException) as erro:
            # Erros 4xx, como "não encontrado", não se resolvem repetindo o pedido.
            # A exceção é o 429, em que o servidor pede para esperar.
            definitivo = (
                isinstance(erro, HTTPError) and erro.code < 500 and erro.code != 429
            )
            if definitivo or tentativa == TENTATIVAS:
                raise ErroIngestao(f"falha ao baixar {url}: {erro}") from erro
        time.sleep(PAUSA_ENTRE_TENTATIVAS_S * tentativa)


def ler_hashes(texto: str) -> dict[str, str]:
    """Converte as linhas "<hash> <caminho>" em um dicionário caminho -> hash."""
    hashes = {}
    for linha in texto.splitlines():
        partes = re.fullmatch(r"([0-9a-f]{64})\s+(\S.*)", linha)
        if partes is None:
            raise ErroIngestao(f"linha inválida na lista de hashes: {linha[:80]!r}")
        hash_oficial, caminho = partes.groups()
        hashes[caminho] = hash_oficial
    return hashes


def calcular_sha256(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()


def obter_arquivo(caminho: str, hashes: dict[str, str], diretorio: Path) -> bool:
    """Garante uma cópia íntegra do arquivo. Devolve True se precisou baixar."""
    if caminho not in hashes:
        raise ErroIngestao("ausente da lista oficial de hashes")

    destino = diretorio / caminho
    if destino.exists():
        if calcular_sha256(destino.read_bytes()) == hashes[caminho]:
            return False
        # Se o novo download falhar, o arquivo corrompido não pode continuar aqui.
        destino.unlink()

    conteudo = baixar(f"{URL_ARQUIVOS}/{caminho}")
    if calcular_sha256(conteudo) != hashes[caminho]:
        raise ErroIngestao("SHA256 diferente do oficial; o conteúdo foi descartado")

    # O nome final só aparece quando a gravação em disco termina. O número do processo
    # no nome temporário impede que duas execuções simultâneas usem o mesmo arquivo.
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(f"{destino.name}.{os.getpid()}.parcial")
    try:
        parcial.write_bytes(conteudo)
        parcial.replace(destino)
    finally:
        parcial.unlink(missing_ok=True)
    return True


def baixar_gravacoes(participantes: int, diretorio: Path) -> int:
    """Obtém todas as gravações, mostra um resumo e devolve o número de falhas."""
    arquivos = listar_arquivos(participantes)
    try:
        hashes = ler_hashes(baixar(URL_HASHES).decode("utf-8"))
    except UnicodeDecodeError as erro:
        raise ErroIngestao(f"lista de hashes ilegível: {erro}") from erro
    print(f"Conferindo {len(arquivos)} arquivos em {diretorio}")

    baixados = existentes = falhas = 0
    with ThreadPoolExecutor(max_workers=DOWNLOADS_SIMULTANEOS) as executor:
        tarefas = {
            executor.submit(obter_arquivo, caminho, hashes, diretorio): caminho
            for caminho in arquivos
        }
        try:
            for tarefa in as_completed(tarefas):
                caminho = tarefas[tarefa]
                try:
                    if tarefa.result():
                        baixados += 1
                        print(f"  baixado: {caminho}")
                    else:
                        existentes += 1
                except (ErroIngestao, OSError) as erro:
                    falhas += 1
                    print(f"  FALHA: {caminho}: {erro}", file=sys.stderr)
        except KeyboardInterrupt:
            # Desiste dos arquivos que ainda estavam na fila.
            executor.shutdown(wait=False, cancel_futures=True)
            raise

    print(f"Baixados: {baixados} | Já existentes: {existentes} | Falhas: {falhas}")
    return falhas


def ler_participantes(texto: str) -> int:
    """Valida o número de participantes informado na linha de comando."""
    limite = config.TOTAL_PARTICIPANTES
    if not texto.isdecimal() or not 1 <= int(texto) <= limite:
        raise argparse.ArgumentTypeError(f"use um número inteiro de 1 a {limite}")
    return int(texto)


def main(argumentos: list[str] | None = None) -> int:
    """Executa a ingestão e devolve o código de saída: 0 se tudo deu certo."""
    analisador = argparse.ArgumentParser(
        prog="python -m eeg_imagetica.ingestao",
        description="Baixa as gravações do projeto e confere o SHA256 de cada uma.",
    )
    analisador.add_argument(
        "--participantes",
        type=ler_participantes,
        default=PARTICIPANTES_PADRAO,
        metavar="N",
        help="quantos participantes baixar, a partir do S001 (padrão: %(default)s)",
    )
    opcoes = analisador.parse_args(argumentos)

    try:
        falhas = baixar_gravacoes(
            opcoes.participantes, config.DIRETORIO_DADOS_ORIGINAIS
        )
    except ErroIngestao as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrompido. Execute de novo para continuar.", file=sys.stderr)
        return 130
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
