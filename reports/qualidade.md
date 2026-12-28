# Qualidade das gravações

Este relatório é gerado por `python -m eeg_imagetica.qualidade`; não o edite à mão. Ele mostra os problemas encontrados nas gravações de EEG (atividade elétrica do cérebro, medida por eletrodos na cabeça) e quais delas ficam fora da análise. Em cada gravação, a pessoa alterna repouso com eventos de imaginação: ela imagina que move a mão esquerda ou a direita.

## Resumo

- Participantes avaliados: 10
- Gravações avaliadas: 30 (incluídas: 30, excluídas: 0)
- Gravações ausentes: nenhuma
- Eventos de imaginação utilizáveis: 230 da mão esquerda e 220 da direita
- Problemas registrados: 70 (aviso: 70)

## Exclusões

Nenhuma gravação foi excluída.

## Problemas encontrados

| Participante | Problema | Efeito | Gravações | Onde | Valor medido |
|---|---|---|---|---|---|
| S001 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S003 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S003 | Amplitude extrema | aviso | R04, R08, R12 | Fp2, Fp1, Fpz, Af7, Af4, Af8, Af3 | 1008 a 1164 µV |
| S004 | Canal destoante | aviso | R04, R08, R12 | Ft8 | 5,68 a 6,58 vezes |
| S007 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S009 | Amplitude extrema | aviso | R04, R08, R12 | Fc6, Fp1, Fpz, Fp2, Af7, Af3, Af4, Af8, F5, F6, F8, F7, Ft8 | 1002 a 1295 µV |
| S010 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8, Afz, P6, O2 | 1009 a 1137 µV |

## Critérios

Um problema pode ser só um aviso, descartar um evento ou excluir a gravação inteira. Os limites foram definidos sem olhar o desempenho de nenhum modelo. A janela de análise vai de 0,5 a 3,5 s depois do início de cada evento.

**Baseados na documentação da base**

- Frequência diferente de 160 Hz: exclui a gravação. Reamostrar acrescentaria uma etapa só para poucas gravações, que também têm outros tempos de tarefa e repouso, segundo [um artigo que usou a base](https://arxiv.org/abs/2212.04172).
- Número, nomes ou ordem dos canais diferentes dos 64 esperados: exclui a gravação, porque o modelo misturaria regiões da cabeça. A documentação informa os eletrodos; a grafia dos nomes e a ordem foram observadas nos arquivos.
- Duração fora de 120 a 130 s: aviso. A documentação fala em dois minutos; a folga é escolha nossa.

**Observado nos 10 primeiros participantes, e não informado na documentação**

- Menos de 7 ou mais de 8 eventos de imaginação de um lado: aviso.

**Escolhas nossas**

- Janela que não cabe no evento, passa do fim da gravação ou é atingida por outro evento: descarta o evento.
- Menos de 4 eventos de imaginação utilizáveis de um dos lados: exclui a gravação.
- Mesmo valor repetido por 0,25 s ou mais: aviso. Se todos os canais pararem dentro da janela de análise, descarta o evento.
- Canal parado em 50% da gravação ou mais: aviso de canal sem sinal.
- Mais de 10% dos canais sem sinal: exclui a gravação.
- Canal que varia mais de 1000 µV em 1 segundo: aviso.
- Canal cuja variação típica em 1 segundo é mais de 5 vezes maior ou menor que a dos demais: aviso.

Os limites de valor repetido, de amplitude e de canal destoante foram escolhidos depois de ver os sinais dos 10 primeiros participantes.

## O que esta avaliação não detecta

- Rótulos trocados entre esquerda e direita, ou uma pessoa que não seguiu a instrução.
- Ruído de amplitude comum, como o da rede elétrica ou o de tensão muscular.
- A qualidade depois do filtro: as medidas usam o sinal original.
