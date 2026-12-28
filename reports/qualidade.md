# Qualidade das gravações

Este relatório é gerado por `python -m eeg_imagetica.qualidade`; não o edite à mão. Ele mostra os problemas encontrados nas gravações de EEG (atividade elétrica do cérebro, medida por eletrodos na cabeça) e quais delas ficam fora da análise. Em cada gravação, a pessoa alterna repouso com eventos de imaginação: ela imagina que move a mão esquerda ou a direita.

## Resumo

- Participantes avaliados: 109
- Gravações avaliadas: 327 (incluídas: 318, excluídas: 9)
- Gravações ausentes: nenhuma
- Eventos de imaginação utilizáveis: 2405 da mão esquerda e 2362 da direita
- Problemas registrados: 1523 (aviso: 1512, descarta o evento: 2, exclui a gravação: 9)

## Exclusões

- S088R04: Frequência de amostragem: 128 Hz, com limite de 160
- S088R08: Frequência de amostragem: 128 Hz, com limite de 160
- S088R12: Frequência de amostragem: 128 Hz, com limite de 160
- S092R04: Frequência de amostragem: 128 Hz, com limite de 160
- S092R08: Frequência de amostragem: 128 Hz, com limite de 160
- S092R12: Frequência de amostragem: 128 Hz, com limite de 160
- S100R04: Frequência de amostragem: 128 Hz, com limite de 160
- S100R08: Frequência de amostragem: 128 Hz, com limite de 160
- S100R12: Frequência de amostragem: 128 Hz, com limite de 160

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
| S013 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F8, F5, F6, Tp7 | 1005 a 1365 µV |
| S015 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8 | 1014 a 1094 µV |
| S017 | Amplitude extrema | aviso | R04, R08, R12 | Fc5, Fc3, Fc2, Fc4, Fc6, C5, C3, C4, Cp5, Cp3, Cp6, Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, Fz, F2, F4, F6, F8, T10, Ft8, Tp8 | 1002 a 1484 µV |
| S019 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F4 | 1051 a 1221 µV |
| S021 | Trecho parado | aviso | R04, R08, R12 | todos os canais, C5 | 0,5 a 0,69 s |
| S021 | Canal destoante | aviso | R04, R08 | C5, F1 | 0,08 a 5,33 vezes |
| S022 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S022 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af8 | 1071 a 1172 µV |
| S023 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8, F5, Po8, F7 | 1001 a 1183 µV |
| S027 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af4, Af8, F8 | 1008 a 1259 µV |
| S028 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, F2, F6, F8, Fc5, Fz, F4, Ft7, T9 | 1006 a 1248 µV |
| S029 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,9 s |
| S030 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,9 s |
| S032 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S032 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af8, P2, Af3, T10 | 1027 a 1203 µV |
| S034 | Trecho parado | aviso | R04 | todos os canais | 0,9 s |
| S035 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S036 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, F2, F4, Iz | 1002 a 1133 µV |
| S037 | Trecho parado | aviso | R04 | todos os canais | 0,9 s |
| S038 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af8 | 1022 a 1095 µV |
| S039 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, F7, Af3, Afz, Af4, Af8, F6, F8 | 1014 a 1488 µV |
| S040 | Amplitude extrema | aviso | R04 | Fp1 | 1010 µV |
| S041 | Trecho parado | aviso | R04, R12 | todos os canais | 0,9 s |
| S043 | Amplitude extrema | aviso | R04, R08, R12 | Fc5, Fc3, Fc1, Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, Fz, F2, F4, Ft7, F6, F8 | 1013 a 1191 µV |
| S043 | Canal destoante | aviso | R04, R08, R12 | T9 | 0,09 vezes |
| S044 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af4, Af8, F7, F5, F4, F6, F8 | 1021 a 1172 µV |
| S045 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8, F5 | 1015 a 1173 µV |
| S046 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S046 | Amplitude extrema | aviso | R04, R08, R12 | Fp2, T9 | 1040 a 1072 µV |
| S048 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F2, F4, F6, F8, Fc5, Fc3, C5, C3, F1, Fz, Ft7, Ft8, T8, C1, Cpz | 1012 a 1263 µV |
| S049 | Amplitude extrema | aviso | R08, R12 | Fc6, Fp1, Fpz, Fp2, Af7 | 1011 a 1112 µV |
| S051 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,9 s |
| S052 | Amplitude extrema | aviso | R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, F7, F5, F3, F4, F6 | 1022 a 1129 µV |
| S053 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af4, Af8 | 1055 a 1140 µV |
| S054 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8, F7, F5, Iz | 1002 a 1182 µV |
| S056 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af8, Af7, Af3, Af4 | 1007 a 1179 µV |
| S057 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S057 | Amplitude extrema | aviso | R08, R12 | Fp1 | 1020 a 1025 µV |
| S059 | Amplitude extrema | aviso | R04, R08, R12 | C5, Fpz, Fp2, Af7, Af8, P7, P5, Fp1, Af3, Af4, Oz | 1008 a 1223 µV |
| S060 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af8, Cz, Cp1, P3, P1, Pz, P8, Po7, Po3, Poz, Po4, Po8, O1, Oz, O2, Iz | 1006 a 1370 µV |
| S061 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S061 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af8, F6, Af3, Af4 | 1017 a 1159 µV |
| S064 | Trecho parado | aviso | R04, R08 | todos os canais | 0,9 s |
| S065 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S065 | Amplitude extrema | aviso | R08, R12 | Fp1, Fpz, Fp2, Af7 | 1006 a 1094 µV |
| S066 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S068 | Amplitude extrema | aviso | R08, R12 | Fp1, Fpz, Fp2, Af8, Cp1, Af7, Af3, F7 | 1002 a 1202 µV |
| S070 | Amplitude extrema | aviso | R08, R12 | Fp1, Fp2, Af7, Af8 | 1020 a 1103 µV |
| S071 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S072 | Trecho parado | aviso | R12 | todos os canais | 0,9 s |
| S074 | Trecho parado | aviso | R04 | todos os canais | 0,9 s |
| S075 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8, F7, F5, Iz, Afz, Af4, F3, F2, F4 | 1001 a 1425 µV |
| S077 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af4, Af8, F6, F8, Af7 | 1014 a 1220 µV |
| S079 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S079 | Amplitude extrema | aviso | R04, R08, R12 | P1, Fpz, Fp2, Af7, Af4, Af8, F7, F5, O1, Oz, O2, Iz, Fc5, Fc3, Fc1, Fcz, Fc2, Fc4, Fc6, C5, C3, C1, Cz, C2, C4, C6, Cp5, Cp3, Cp1, Cpz, Cp2, Cp4, Cp6, Af3, Afz, F3, F1, Fz, F2, F4, F6, F8, Ft7, Ft8, T7, T8, T9, T10, Tp7, Tp8, P7, P5, P3, Pz, P2, P4, P6, P8, Po7, Po3, Poz, Po4, Po8 | 1001 a 1461 µV |
| S079 | Canal destoante | aviso | R04, R08, R12 | P1, Fp1 | 0,09 a 6,81 vezes |
| S080 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af8, P2 | 1010 a 1110 µV |
| S083 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S083 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af8, Af4 | 1013 a 1150 µV |
| S084 | Amplitude extrema | aviso | R04, R08, R12 | Po3, Fp1, Fpz, Fp2, Af7 | 1005 a 1193 µV |
| S086 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S086 | Amplitude extrema | aviso | R04, R08, R12 | Fc5, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, F6, F8, Ft7, P1, Fc2, Fz, F2, F4 | 1006 a 1154 µV |
| S086 | Canal destoante | aviso | R04, R08, R12 | Fp1 | 0,09 a 0,11 vezes |
| S087 | Amplitude extrema | aviso | R12 | Fp1, Fpz, Fp2, Af8 | 1073 a 1109 µV |
| S088 | Frequência de amostragem | exclui a gravação | R04, R08, R12 | gravação inteira | 128 Hz |
| S088 | Quantidade de eventos | aviso | R04, R08, R12 | esquerda | 9 a 10 eventos |
| S088 | Quantidade de eventos | aviso | R04, R08, R12 | direita | 9 a 10 eventos |
| S088 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S088 | Amplitude extrema | aviso | R04, R08, R12 | Fc5, Fc3, Fc1, Fcz, Fc2, Fc4, Fc6, C5, C3, C1, Cz, C2, C4, C6, Cp5, Cp3, Cp1, Cpz, Cp2, Cp4, Cp6, Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, Fz, F2, F4, F6, F8, Ft7, Ft8, T7, T8, T9, T10, Tp7, Tp8, P7, P5, P3, P1, Pz, P2, P4, P6, P8, Po7, Po3, Poz, Po4, Po8, O1, Oz, O2, Iz | 1021 a 1403 µV |
| S090 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af8, Afz, Af4, F7, F5 | 1008 a 1207 µV |
| S091 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F4, F8, F2 | 1003 a 1213 µV |
| S092 | Frequência de amostragem | exclui a gravação | R04, R08, R12 | gravação inteira | 128 Hz |
| S092 | Quantidade de eventos | aviso | R04, R08, R12 | esquerda | 9 eventos |
| S092 | Quantidade de eventos | aviso | R04, R08, R12 | direita | 10 eventos |
| S092 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S092 | Amplitude extrema | aviso | R04 | Fp1, Fpz, Fp2, Af7 | 1025 a 1103 µV |
| S094 | Amplitude extrema | aviso | R04, R08, R12 | Fc3, C5, Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F1, F6, F8, Ft7, Ft8, F5, F3 | 1041 a 1424 µV |
| S095 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S095 | Amplitude extrema | aviso | R04, R08, R12 | C5, Fp1, Af7, Af4 | 1006 a 1254 µV |
| S096 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S096 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F6, F7, F5, F3, F4, F8, T10, Fc3, Fc4, Fc6, C4, C6, Cp4, F1, Fz, F2, Ft8, T9, P6, P8 | 1002 a 1414 µV |
| S097 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Fc5, Fc3, Fcz, Fc2, Fc4, Fc6, C5, C3, C1, Cz, C2, C6, Cp1, Cpz, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, Fz, F2, F4, F8, Ft7, Ft8, T7, T8, T9, T10, Tp7, Tp8, P7, P5, P3, P1, Pz, P2, P4, P6, P8, Po7, Po3, Poz, Po4, Po8, O1, Oz, O2, Iz | 1002 a 1223 µV |
| S097 | Canal destoante | aviso | R04, R08, R12 | Af7 | 0,09 a 0,15 vezes |
| S099 | Amplitude extrema | aviso | R04, R08, R12 | Cp4, Fp1, Fpz, Fp2, Af7, Af8, Af4, F7, F8 | 1025 a 1347 µV |
| S100 | Frequência de amostragem | exclui a gravação | R04, R08, R12 | gravação inteira | 128 Hz |
| S100 | Quantidade de eventos | aviso | R04, R08, R12 | esquerda | 6 eventos |
| S100 | Quantidade de eventos | aviso | R04, R08, R12 | direita | 6 eventos |
| S100 | Canal destoante | aviso | R04, R08, R12 | Fc5 | 0,08 vezes |
| S100 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Afz, Af4, Af8, F7, F5, F3, F1, Fz, F2, F4 | 1006 a 1151 µV |
| S101 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S101 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af3, Af4, Af8 | 1010 a 1108 µV |
| S103 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S103 | Amplitude extrema | aviso | R08 | Fp1, Fpz, Fp2 | 1040 a 1118 µV |
| S104 | Trecho parado | aviso | R04 | Af8 | 1,38 s |
| S104 | Duração da gravação | aviso | R08 | gravação inteira | 106 s |
| S104 | Janela inválida | descarta o evento | R08 | evento 26 da R08: evento curto | 2,98 s |
| S104 | Quantidade de eventos | aviso | R08 | direita | 6 eventos |
| S104 | Trecho parado | descarta o evento | R08 | evento 26 da R08: todos os canais | 0,53 s |
| S105 | Canal destoante | aviso | R04, R08, R12 | Fc5, Fc1 | 0,02 a 0,09 vezes |
| S106 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S106 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7 | 1026 a 1098 µV |
| S107 | Trecho parado | aviso | R04, R08, R12 | todos os canais | 0,5 s |
| S107 | Amplitude extrema | aviso | R04, R08, R12 | Af8 | 1017 a 1094 µV |
| S108 | Amplitude extrema | aviso | R04, R08, R12 | Fp1, Fpz, Fp2, Af7, Af4, Af8, F7, F8, Ft7 | 1041 a 1338 µV |
| S109 | Canal destoante | aviso | R04, R08, R12 | C4 | 5,13 a 5,39 vezes |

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
