"""Caminhos e constantes usados em todas as etapas do projeto.

Base de dados: PhysioNet EEG Motor Movement/Imagery 1.0.0
https://physionet.org/content/eegmmidb/1.0.0/
"""

from pathlib import Path

# Este arquivo fica em <raiz>/src/eeg_imagetica/config.py: a raiz está dois níveis
# acima da pasta do pacote. Isso vale porque o projeto é instalado em modo editável.
RAIZ_PROJETO = Path(__file__).resolve().parents[2]

# Os dados ficam fora do Git (veja o .gitignore).
DIRETORIO_DADOS = RAIZ_PROJETO / "data"

# Arquivos exatamente como publicados pela PhysioNet. Nenhuma etapa deve alterá-los.
DIRETORIO_DADOS_ORIGINAIS = DIRETORIO_DADOS / "originais"

# Tabelas que descrevem as gravações e os eventos, geradas por catalogo.py.
DIRETORIO_CATALOGO = DIRETORIO_DADOS / "catalogo"

# Participantes da base, numerados de S001 a S109.
TOTAL_PARTICIPANTES = 109

# Gravações em que a pessoa imagina abrir e fechar a mão esquerda ou a direita.
GRAVACOES = ("R04", "R08", "R12")

# Significado dos eventos anotados nessas gravações. Em outras gravações da base,
# T1 e T2 têm outro significado (as duas mãos e os dois pés, por exemplo).
EVENTOS = {
    "T0": "repouso",
    "T1": "esquerda",
    "T2": "direita",
}

# Eventos que o modelo deve distinguir. O repouso fica de fora.
EVENTOS_IMAGINACAO = ("T1", "T2")

# Faixa de frequência mantida pelo filtro, em hertz. Reúne os ritmos mu (8 a 13 Hz)
# e beta (13 a 30 Hz), que mudam quando alguém imagina um movimento.
FREQUENCIA_MINIMA_HZ = 8.0
FREQUENCIA_MAXIMA_HZ = 30.0

# Trecho analisado de cada evento, em segundos contados a partir do seu início.
JANELA_INICIO_S = 0.5
JANELA_FIM_S = 3.5
