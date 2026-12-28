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

# Tabelas de problemas e de decisões por gravação, geradas por qualidade.py.
DIRETORIO_QUALIDADE = DIRETORIO_DADOS / "qualidade"

# Relatório para leitura, versionado no Git.
RELATORIO_QUALIDADE = RAIZ_PROJETO / "reports" / "qualidade.md"

# Trechos de sinal filtrados, um arquivo por participante, gerados por
# preprocessamento.py.
DIRETORIO_PREPROCESSADOS = DIRETORIO_DADOS / "preprocessados"

# Previsão do modelo para cada evento, gerada por modelo.py.
DIRETORIO_PREVISOES = DIRETORIO_DADOS / "previsoes"

# Resultados para leitura, versionados no Git.
RELATORIO_RESULTADOS = RAIZ_PROJETO / "reports" / "resultados.md"
FIGURA_RESULTADOS = RAIZ_PROJETO / "reports" / "acuracia_por_participante.png"

# Participantes da base, numerados de S001 a S109.
TOTAL_PARTICIPANTES = 109

# Gravações em que a pessoa imagina abrir e fechar a mão esquerda ou a direita.
GRAVACOES = ("R04", "R08", "R12")

# Amostras por segundo, segundo a documentação da base.
FREQUENCIA_AMOSTRAGEM_HZ = 160.0

# Os 64 canais, com os nomes e a ordem em que aparecem nos arquivos.
# fmt: off
CANAIS = (
    "Fc5.", "Fc3.", "Fc1.", "Fcz.", "Fc2.", "Fc4.", "Fc6.",
    "C5..", "C3..", "C1..", "Cz..", "C2..", "C4..", "C6..",
    "Cp5.", "Cp3.", "Cp1.", "Cpz.", "Cp2.", "Cp4.", "Cp6.",
    "Fp1.", "Fpz.", "Fp2.",
    "Af7.", "Af3.", "Afz.", "Af4.", "Af8.",
    "F7..", "F5..", "F3..", "F1..", "Fz..", "F2..", "F4..", "F6..", "F8..",
    "Ft7.", "Ft8.",
    "T7..", "T8..", "T9..", "T10.",
    "Tp7.", "Tp8.",
    "P7..", "P5..", "P3..", "P1..", "Pz..", "P2..", "P4..", "P6..", "P8..",
    "Po7.", "Po3.", "Poz.", "Po4.", "Po8.",
    "O1..", "Oz..", "O2..",
    "Iz..",
)
# fmt: on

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

# --- Limites da avaliação de qualidade ---
# Definidos sem olhar o desempenho de nenhum modelo: ajustá-los pelo resultado tornaria
# a avaliação final otimista demais. O relatório de qualidade informa a origem deles.

# A documentação fala em dois minutos por gravação. A folga é escolha nossa.
DURACAO_MINIMA_S = 120.0
DURACAO_MAXIMA_S = 130.0

# Observado nos 10 primeiros participantes: 8 eventos de um lado e 7 do outro.
EVENTOS_POR_LADO_MINIMO = 7
EVENTOS_POR_LADO_MAXIMO = 8

# Escolha nossa: com 3 ou menos, resta menos da metade dos 7 ou 8 previstos.
EVENTOS_UTEIS_MINIMO = 4

# Escolha nossa: um sinal vivo oscila o tempo todo, e repetir o mesmo valor por 0,25 s
# (40 amostras) indica falta de sinal.
PARADA_MINIMA_S = 0.25

# Escolha nossa: parado em metade da gravação, ou mais, o canal conta como sem sinal.
CANAL_PARADO_PCT = 50.0

# Escolha nossa: acima de 10% dos canais (7 dos 64), preferimos não usar a gravação.
CANAIS_SEM_SINAL_MAXIMO_PCT = 10.0

# Escolha nossa: o EEG costuma ter dezenas de microvolts, e uma piscada, centenas.
AMPLITUDE_MAXIMA_UV = 1000.0

# Escolha nossa: perto dos olhos, as piscadas fazem um canal variar até umas 4 vezes
# mais que os outros. Só apontamos diferenças acima de 5 vezes.
RAZAO_DESTOANTE = 5.0

# --- Modelo e avaliação ---
# Escolhas fixadas antes de ver qualquer resultado. Há uma única configuração: testar
# várias e ficar com a melhor faria o acerto parecer maior do que é.

# O CSP resume os 64 canais em 6 combinações, e o LDA separa os dois lados.
COMPONENTES_CSP = 6

# Os participantes são divididos em 5 grupos; cada grupo é testado uma vez, com o modelo
# treinado nos outros 4.
DIVISOES = 5

# Confiança do intervalo da média entre participantes.
CONFIANCA = 0.95

# No teste individual, chance aceita de apontar por engano quem só acertou por sorte.
SIGNIFICANCIA = 0.05

# Escolha nossa: com menos participantes que isto, o resultado é chamado de preliminar.
PARTICIPANTES_PARA_CONCLUIR = 30
