# Imaginação de movimento em EEG: mão esquerda ou direita

Um modelo simples distingue a imaginação de movimento da mão esquerda e da direita em pessoas cujos dados ele nunca viu? O EEG (eletroencefalograma) mede a atividade elétrica do cérebro com eletrodos na cabeça.

**Em média, sim, mas com acerto modesto.** Em 106 participantes, o acerto médio por pessoa foi de **61,08%**, com intervalo de 95% (a incerteza da média) entre **58,53% e 63,63%**. O acaso é **50,45%**: é o que se acerta ao chutar sempre o lado mais comum do treino.

![Acerto de cada participante, em ordem crescente, com a média e o acaso](reports/acuracia_por_participante.png)

## O que os resultados permitem concluir

- Nesta base, o modelo distinguiu os dois lados, em média, acima do acaso em pessoas que ficaram fora do treino. O intervalo inteiro está acima do acaso.
- O acerto varia muito entre pessoas: de 40% a 95,56%, com mediana de 57,78%.
- 38 dos 106 participantes ficaram individualmente acima do acaso. Esses testes são **exploratórios**: se o modelo só chutasse, ainda esperaríamos em média até 5,3 resultados assim, por sorte, e não houve correção por serem muitos.

## O que eles não permitem concluir

- Que o acerto venha só da imaginação do movimento. O alvo aparece à esquerda ou à direita da tela, então olhos, músculos ou a resposta visual podem contribuir. Isso não foi testado.
- Que o modelo sirva para uso prático ou clínico.
- Que funcione para uma pessoa qualquer: a média não garante o resultado individual.
- Por que o acerto é maior em algumas pessoas, ou em que sinais o modelo se baseia. Isso não foi analisado.
- Que o resultado se repita com outras pessoas, equipamentos ou condições.

O intervalo é **aproximado**, porque os treinos das divisões têm pessoas em comum. Os números completos estão em [reports/resultados.md](reports/resultados.md).

## Dados

A base é a [EEG Motor Movement/Imagery Dataset 1.0.0](https://physionet.org/content/eegmmidb/1.0.0/), da PhysioNet, com 109 participantes e 64 canais (um por eletrodo). Foram usadas as gravações R04, R08 e R12, em que a pessoa imagina abrir e fechar a mão esquerda ou a direita. Em outras gravações, os mesmos marcadores de eventos significam outra coisa. O repouso ficou de fora.

- **Excluídos:** S088, S092 e S100 (9 gravações), por terem frequência de amostragem de 128 Hz em vez de 160 Hz. Também foi descartado um evento de imaginação do S104.
- **Restaram:** 106 participantes e 4767 eventos de imaginação.
- **S089:** [um artigo](https://arxiv.org/abs/2212.04172) relata rótulos incorretos nesse participante. Isso não pôde ser confirmado aqui, e ele foi mantido. A decisão foi tomada antes de ver o resultado com todos os participantes.

Todos os problemas encontrados e os critérios de exclusão estão em [reports/qualidade.md](reports/qualidade.md).

## Como foi feito

1. **Ingestão:** baixa as gravações e confere o SHA256 (uma impressão digital do arquivo).
2. **Catálogo:** organiza em tabelas as gravações e os marcadores de eventos.
3. **Qualidade:** registra problemas e decide o que excluir.
4. **Pré-processamento:** mantém as frequências de 8 a 30 Hz e recorta de 0,5 a 3,5 s de cada evento de imaginação.
5. **Modelo:** o CSP (*Common Spatial Patterns*) combina os 64 canais em 6 sinais cuja potência (a intensidade da oscilação) ajuda a diferenciar os lados; o LDA (análise discriminante linear) traça a separação entre os lados.

**Treino e teste são separados por participante, não por trechos de EEG.** Os participantes formam 5 grupos, e cada grupo é testado com um modelo treinado nos outros 4. Trechos da mesma pessoa se parecem: se estivessem no treino e no teste, o acerto não responderia à pergunta sobre pessoas novas.

O modelo e a forma de avaliar foram fixados antes de ver qualquer resultado, e nenhuma alternativa foi testada. O primeiro teste, com 10 participantes, ficou no nível do acaso (acerto médio de 50%). O método não mudou depois disso.

## Como reproduzir

Requisitos:

- macOS ou Linux, com Git, Python 3.14 e acesso à internet.
- Cerca de 1,3 GB livres para a pasta `data/`.
- Memória: a etapa do modelo usou 5 GB no macOS com `MallocLargeCache=0`; sem essa variável, a estimativa é de 11 GB.

Em um Mac, o download levou cerca de 5 minutos, e as demais etapas, cerca de 1 minuto. As versões em `requirements-lock.txt` foram fixadas no macOS arm64 e não foram testadas em outro sistema.

```bash
git clone https://github.com/mateusbhering/eeg-imagetica-motora.git
cd eeg-imagetica-motora
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
pytest   # testes

python -m eeg_imagetica.ingestao --participantes 109
python -m eeg_imagetica.catalogo
python -m eeg_imagetica.qualidade
python -m eeg_imagetica.preprocessamento
MallocLargeCache=0 python -m eeg_imagetica.modelo
```

As etapas `qualidade` e `modelo` reescrevem os arquivos de `reports/`.

**Versão menor:** em um clone novo, troque `109` por `10`. Os relatórios serão sobrescritos com um resultado preliminar, só desses 10 participantes; `git restore reports/` recupera os originais. Se `data/` já tiver mais participantes, `--participantes 10` limita apenas o download: as etapas seguintes continuam usando todos os que estão em disco.

## Estrutura

```
src/eeg_imagetica/   código das etapas; limites e escolhas em config.py
tests/               testes automatizados
reports/             relatórios e figura gerados pelo código
data/                dados baixados e gerados (fora do Git)
```

## Licenças e créditos

O código está sob a [licença MIT](LICENSE). Os dados são distribuídos sob a [Open Data Commons Attribution License v1.0](https://physionet.org/content/eegmmidb/view-license/1.0.0/). Citações pedidas pela PhysioNet:

- Schalk, G. (2009). EEG Motor Movement/Imagery Dataset (version 1.0.0). PhysioNet. RRID:SCR_007345. <https://doi.org/10.13026/C28G6P>
- Schalk, G., McFarland, D. J., Hinterberger, T., Birbaumer, N., Wolpaw, J. R. (2004). BCI2000: A General-Purpose Brain-Computer Interface (BCI) System. *IEEE Transactions on Biomedical Engineering*, 51(6), 1034-1043.
- Pollard, T., Moody, B. E., Lehman, L., Gow, B., Fernandes, C., Xie, C., Johnson, A., Mark, R. G., Heldt, T. (2026). PhysioNet as a global platform for biomedical research. *Nature Health*. <https://doi.org/10.1038/s44360-026-00096-z>

## Uso de IA

O código e os textos foram escritos com ajuda de agentes de IA, sob a direção do autor.
