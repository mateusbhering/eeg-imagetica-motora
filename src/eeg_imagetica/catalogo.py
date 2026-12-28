"""Descreve em duas tabelas Parquet as gravações baixadas e os seus eventos.

Uso, com o ambiente virtual ativado e depois da ingestão:

    python -m eeg_imagetica.catalogo

- gravacoes.parquet: uma linha por arquivo EDF;
- eventos.parquet: uma linha por anotação, inclusive as de repouso.

As duas se ligam pelas colunas "participante" e "gravacao". O catálogo registra os
dados como estão; decidir se uma gravação serve ou não é papel da etapa de qualidade.
"""

import argparse
import os
import sys
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import mne
import pyarrow as pa
import pyarrow.parquet as pq

from eeg_imagetica import config
from eeg_imagetica.ingestao import listar_arquivos

ESQUEMA_GRAVACOES = pa.schema(
    {
        "participante": pa.string(),  # S001
        "gravacao": pa.string(),  # R04
        "caminho": pa.string(),  # relativo a data/originais
        "frequencia_hz": pa.float64(),
        "canais_eeg": pa.int64(),
        "amostras": pa.int64(),  # por canal
        "duracao_s": pa.float64(),
    }
)

ESQUEMA_EVENTOS = pa.schema(
    {
        "participante": pa.string(),
        "gravacao": pa.string(),
        "ordem": pa.int64(),  # posição na gravação, a partir de 1
        "codigo": pa.string(),  # T0, T1 ou T2
        "rotulo": pa.string(),
        "inicio_s": pa.float64(),  # contado a partir do início da gravação
        "duracao_s": pa.float64(),
    }
)


class ErroCatalogo(Exception):
    """Falha que impede gerar um catálogo completo."""


def avisar(mensagem: str) -> None:
    print(f"Aviso: {mensagem}", file=sys.stderr)


def encontrar_arquivos(diretorio: Path) -> list[str]:
    """Lista, em ordem, as gravações do projeto que existem em disco."""
    existentes = {
        arquivo.relative_to(diretorio).as_posix()
        for arquivo in diretorio.rglob("*.edf")
    }
    previstos = listar_arquivos(config.TOTAL_PARTICIPANTES)
    encontrados = [caminho for caminho in previstos if caminho in existentes]

    # Em outras gravações da base, T1 e T2 não significam esquerda e direita.
    for caminho in sorted(existentes.difference(previstos)):
        avisar(f"{caminho} não faz parte do projeto e foi ignorado")
    if not encontrados:
        raise ErroCatalogo(
            f"nenhuma gravação encontrada em {diretorio}. "
            "Execute antes: python -m eeg_imagetica.ingestao"
        )
    return encontrados


def avisar_gravacoes_ausentes(encontrados: list[str]) -> None:
    """Avisa quando um participante presente não tem todas as gravações."""
    participantes = {caminho.split("/")[0] for caminho in encontrados}
    for caminho in listar_arquivos(config.TOTAL_PARTICIPANTES):
        if caminho.split("/")[0] in participantes and caminho not in encontrados:
            avisar(f"{caminho} não foi encontrado")


@contextmanager
def abrir_edf(arquivo: Path, carregar_sinal: bool = False) -> Iterator[mne.io.BaseRaw]:
    """Abre um EDF, para uso com "with". Um arquivo incompleto gera erro."""
    with warnings.catch_warnings():
        # O MNE apenas avisa quando o arquivo está incompleto; aqui isso é um erro.
        warnings.filterwarnings("error", message="Number of records from the header")
        # Ao abrir o arquivo, o MNE recorta os eventos que passam do fim da gravação.
        # Esse recorte não nos afeta, porque ler_edf() lê as anotações à parte.
        warnings.filterwarnings("ignore", message="(Limited|Omitted) .* annotation")
        with mne.io.read_raw_edf(
            arquivo, preload=carregar_sinal, verbose="WARNING"
        ) as sinal:
            yield sinal


def ler_edf(arquivo: Path) -> tuple[dict, mne.Annotations]:
    """Lê o cabeçalho e as anotações de um EDF, sem carregar os sinais."""
    with abrir_edf(arquivo) as sinal:
        cabecalho = {
            "frequencia_hz": sinal.info["sfreq"],
            "canais_eeg": sinal.get_channel_types().count("eeg"),
            "amostras": sinal.n_times,
            "duracao_s": sinal.n_times / sinal.info["sfreq"],
        }
    # Esta função procura as anotações no arquivo inteiro, inclusive entre os sinais. Um
    # falso evento é muito improvável, e um código desconhecido gera erro mais adiante.
    return cabecalho, mne.read_annotations(arquivo)


def descrever_gravacao(caminho: str, diretorio: Path) -> tuple[dict, list[dict]]:
    """Monta a linha da gravação e as linhas dos seus eventos."""
    try:
        cabecalho, anotacoes = ler_edf(diretorio / caminho)
    except Exception as erro:  # o MNE usa vários tipos de erro para arquivos inválidos
        raise ErroCatalogo(f"não foi possível ler {caminho}: {erro}") from erro

    nome = Path(caminho).stem  # S001R04
    chave = {"participante": nome[:4], "gravacao": nome[4:]}

    eventos = []
    for ordem, anotacao in enumerate(anotacoes, start=1):
        codigo = str(anotacao["description"])
        if codigo not in config.EVENTOS:
            raise ErroCatalogo(
                f"código de evento desconhecido em {caminho}: {codigo!r}"
            )
        eventos.append(
            chave
            | {
                "ordem": ordem,
                "codigo": codigo,
                "rotulo": config.EVENTOS[codigo],
                "inicio_s": float(anotacao["onset"]),
                "duracao_s": float(anotacao["duration"]),
            }
        )
    if not eventos:
        avisar(f"{caminho} não tem nenhum evento anotado")
    return chave | {"caminho": caminho} | cabecalho, eventos


@contextmanager
def substituir_pasta(destino: Path) -> Iterator[Path]:
    """Entrega uma pasta nova, para uso com "with", e no fim a põe no lugar da antiga.

    Assim, os arquivos em "destino" são sempre completos e da mesma execução.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    # Uma falha ao apagar a pasta temporária não invalida os arquivos já salvos.
    with TemporaryDirectory(
        dir=destino.parent, prefix=f".{destino.name}-", ignore_cleanup_errors=True
    ) as temporario:
        nova, antiga = Path(temporario) / "nova", Path(temporario) / "antiga"
        nova.mkdir()
        yield nova
        if destino.exists():
            # A pasta antiga é apagada junto com a temporária.
            destino.rename(antiga)
        try:
            nova.rename(destino)
        except OSError:
            # Devolve a pasta anterior antes que a pasta temporária seja apagada.
            if antiga.exists() and not destino.exists():
                antiga.rename(destino)
            raise


@contextmanager
def substituir_arquivo(destino: Path) -> Iterator[Path]:
    """Entrega um caminho temporário e, no fim, o põe no lugar do arquivo antigo."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(f".{destino.name}.{os.getpid()}.parcial")
    try:
        yield parcial
        parcial.replace(destino)
    finally:
        parcial.unlink(missing_ok=True)


def salvar_tabelas(tabelas: dict[str, pa.Table], destino: Path) -> None:
    """Grava as tabelas em Parquet, trocando a pasta inteira de uma vez."""
    with substituir_pasta(destino) as nova:
        for nome, tabela in tabelas.items():
            pq.write_table(tabela, nova / f"{nome}.parquet")


def gerar_catalogo(origem: Path, destino: Path) -> None:
    """Lê todas as gravações, salva as tabelas e mostra um resumo."""
    caminhos = encontrar_arquivos(origem)
    avisar_gravacoes_ausentes(caminhos)

    gravacoes, eventos = [], []
    for caminho in caminhos:
        gravacao, eventos_da_gravacao = descrever_gravacao(caminho, origem)
        gravacoes.append(gravacao)
        eventos.extend(eventos_da_gravacao)
    tabelas = {
        "gravacoes": pa.Table.from_pylist(gravacoes, ESQUEMA_GRAVACOES),
        "eventos": pa.Table.from_pylist(eventos, ESQUEMA_EVENTOS),
    }
    salvar_tabelas(tabelas, destino)

    participantes = {gravacao["participante"] for gravacao in gravacoes}
    codigos = [evento["codigo"] for evento in eventos]
    print(f"Catálogo salvo em {destino}")
    print(f"Participantes: {len(participantes)} | Gravações: {len(gravacoes)}")
    contagens = [
        f"{rotulo} ({codigo}): {codigos.count(codigo)}"
        for codigo, rotulo in config.EVENTOS.items()
    ]
    print(f"Eventos: {len(eventos)} | " + " | ".join(contagens))


def main(argumentos: list[str] | None = None) -> int:
    """Executa a catalogação e devolve o código de saída: 0 se tudo deu certo."""
    argparse.ArgumentParser(
        prog="python -m eeg_imagetica.catalogo",
        description="Gera as tabelas de gravações e de eventos dos arquivos baixados.",
    ).parse_args(argumentos)

    try:
        gerar_catalogo(config.DIRETORIO_DADOS_ORIGINAIS, config.DIRETORIO_CATALOGO)
    except (ErroCatalogo, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        print("O catálogo não foi atualizado.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
