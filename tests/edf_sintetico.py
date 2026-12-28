"""Cria arquivos EDF+ mínimos para os testes."""

import numpy as np

CANAIS = ("C3..", "C4..")
EVENTOS = [(0, 4.2, "T0"), (4.2, 4.1, "T1"), (8.3, 1.7, "T2")]
BYTES_DE_ANOTACAO = 1000  # por bloco de 1 segundo


def criar_edf(
    caminho, eventos=EVENTOS, frequencia=160, duracao=10, canais=CANAIS, sinal=None
):
    """Escreve um EDF+ com as anotações pedidas e o sinal em microvolts.

    O sinal tem uma linha por canal e usa números inteiros; sem ele, tudo fica zerado.

    Um EDF+ tem um cabeçalho de texto, com campos de largura fixa, seguido de blocos
    de dados. Aqui, cada bloco dura 1 segundo e termina com um trecho de anotações.
    """
    n = len(canais)
    if sinal is None:
        sinal = np.zeros((n, frequencia * duracao))
    geral = [
        ("0", 8),  # versão
        ("X X X X", 80),  # paciente
        ("Startdate 12-AUG-2009 X X X", 80),
        ("12.08.09", 8),
        ("16.15.00", 8),
        (256 * (n + 2), 8),  # tamanho do cabeçalho
        ("EDF+C", 44),
        (duracao, 8),  # quantidade de blocos
        (1, 8),  # duração de cada bloco, em segundos
        (n + 1, 4),
    ]
    por_canal = [
        ([*canais, "EDF Annotations"], 16),
        ([""] * (n + 1), 80),  # sensor
        (["uV"] * n + [""], 8),
        ([-8092] * n + [-1], 8),  # mínimo físico
        ([8092] * n + [1], 8),  # máximo físico
        ([-8092] * n + [-32768], 8),  # mínimo digital
        ([8092] * n + [32767], 8),  # máximo digital
        ([""] * (n + 1), 80),  # filtros
        ([frequencia] * n + [BYTES_DE_ANOTACAO // 2], 8),  # amostras por bloco
        ([""] * (n + 1), 32),  # reservado
    ]
    campos = geral + [(v, largura) for vs, largura in por_canal for v in vs]
    cabecalho = "".join(str(valor).ljust(largura) for valor, largura in campos)

    blocos = b""
    for segundo in range(duracao):
        anotacoes = f"+{segundo}\x14\x14\x00"
        if segundo == 0:
            for inicio, duracao_evento, codigo in eventos:
                anotacoes += f"+{inicio}\x15{duracao_evento}\x14{codigo}\x14\x00"
        assert len(anotacoes) <= BYTES_DE_ANOTACAO
        trecho = sinal[:, segundo * frequencia : (segundo + 1) * frequencia]
        blocos += trecho.astype("<i2").tobytes()  # 2 bytes por amostra
        blocos += anotacoes.encode().ljust(BYTES_DE_ANOTACAO, b"\x00")

    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(cabecalho.encode() + blocos)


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
