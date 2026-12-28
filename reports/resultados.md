# Resultados

Este relatório é gerado por `python -m eeg_imagetica.modelo`; não o edite à mão.

**Pergunta:** um modelo simples distingue a imaginação de movimento da mão esquerda e da direita em pessoas cujos dados ele nunca viu?

**Resposta:** O modelo distinguiu os dois lados, em média, acima do acaso em pessoas que nunca viu: o acerto médio foi de 61,08%, com intervalo de 95% entre 58,53% e 63,63%, e o acaso é 50,45%. O intervalo inteiro está acima do acaso.

## Acerto por participante

| Medida | Valor |
|---|---|
| Participantes | 106 |
| Eventos de imaginação | 4767 |
| Acerto médio | 61,08% |
| Intervalo de 95% da média | 58,53% a 63,63% |
| Mediana | 57,78% |
| Desvio padrão entre participantes | 13,23 pontos percentuais |
| Menor e maior acerto | 40% e 95,56% |
| Sempre chutar o lado mais comum do treino | 50,45% |
| Acaso usado na comparação | 50,45% |

![Acerto de cada participante, em ordem crescente, com a média e o acaso](acuracia_por_participante.png)

Individualmente, 38 de 106 participantes tiveram acerto acima do que o acaso explicaria (teste binomial, com limite de 5%). Se o modelo só chutasse, ainda esperaríamos em média até 5,3 resultados assim, por sorte. Por isso, esses testes individuais são exploratórios: não há correção por serem muitos, e os eventos de uma mesma pessoa podem não ser independentes.

## Acertos e erros por lado

| Lado verdadeiro | Previsto: esquerda | Previsto: direita | Acerto |
|---|---|---|---|
| esquerda | 1508 | 897 | 62,7% |
| direita | 958 | 1404 | 59,44% |

O modelo previu "esquerda" em 51,73% dos eventos.

## Como foi feito

- **Modelo:** CSP com 6 componentes, que combina os canais, seguido de LDA, que separa os dois lados. Os demais parâmetros são os padrões das bibliotecas.
- **Avaliação:** os participantes foram divididos em 5 grupos. Cada grupo foi testado com um modelo treinado só com os outros, então ninguém aparece no treino e no teste ao mesmo tempo.
- **Uma única configuração:** essas escolhas foram fixadas antes de ver qualquer resultado, e nenhuma alternativa foi testada.
- **Intervalo:** é o intervalo t de Student da média entre participantes. A unidade é a pessoa, porque os eventos da mesma pessoa se parecem entre si.
- **Acaso:** é o acerto de sempre chutar o lado mais comum do treino, nas mesmas divisões, e nunca menos de 50%.

## Limitações

- Os treinos das divisões têm pessoas em comum, então os acertos não são totalmente independentes, e o intervalo é aproximado.
- O acerto pode não vir só da imaginação do movimento. O alvo aparece à esquerda ou à direita da tela, então olhos, músculos ou a resposta visual podem contribuir. Isso não foi testado.
- Um acerto acima do acaso não quer dizer que o modelo sirva para uso prático.
- O resultado vale para as condições desta base e pode não se repetir em outras.

## Todos os participantes

| Participante | Eventos | Acertos | Acerto | Acima do acaso no teste individual |
|---|---|---|---|---|
| S001 | 45 | 25 | 55,56% | não |
| S002 | 45 | 36 | 80% | sim |
| S003 | 45 | 20 | 44,44% | não |
| S004 | 45 | 24 | 53,33% | não |
| S005 | 45 | 21 | 46,67% | não |
| S006 | 45 | 24 | 53,33% | não |
| S007 | 45 | 42 | 93,33% | sim |
| S008 | 45 | 27 | 60% | não |
| S009 | 45 | 28 | 62,22% | não |
| S010 | 45 | 32 | 71,11% | sim |
| S011 | 45 | 22 | 48,89% | não |
| S012 | 45 | 23 | 51,11% | não |
| S013 | 45 | 38 | 84,44% | sim |
| S014 | 45 | 28 | 62,22% | não |
| S015 | 45 | 28 | 62,22% | não |
| S016 | 45 | 27 | 60% | não |
| S017 | 45 | 31 | 68,89% | sim |
| S018 | 45 | 22 | 48,89% | não |
| S019 | 45 | 29 | 64,44% | sim |
| S020 | 45 | 22 | 48,89% | não |
| S021 | 45 | 24 | 53,33% | não |
| S022 | 45 | 24 | 53,33% | não |
| S023 | 45 | 25 | 55,56% | não |
| S024 | 45 | 26 | 57,78% | não |
| S025 | 45 | 30 | 66,67% | sim |
| S026 | 45 | 39 | 86,67% | sim |
| S027 | 45 | 25 | 55,56% | não |
| S028 | 45 | 20 | 44,44% | não |
| S029 | 45 | 42 | 93,33% | sim |
| S030 | 45 | 27 | 60% | não |
| S031 | 45 | 42 | 93,33% | sim |
| S032 | 45 | 29 | 64,44% | sim |
| S033 | 45 | 32 | 71,11% | sim |
| S034 | 45 | 38 | 84,44% | sim |
| S035 | 45 | 23 | 51,11% | não |
| S036 | 45 | 20 | 44,44% | não |
| S037 | 45 | 23 | 51,11% | não |
| S038 | 45 | 22 | 48,89% | não |
| S039 | 45 | 21 | 46,67% | não |
| S040 | 45 | 23 | 51,11% | não |
| S041 | 45 | 31 | 68,89% | sim |
| S042 | 45 | 37 | 82,22% | sim |
| S043 | 45 | 32 | 71,11% | sim |
| S044 | 45 | 28 | 62,22% | não |
| S045 | 45 | 27 | 60% | não |
| S046 | 45 | 24 | 53,33% | não |
| S047 | 45 | 23 | 51,11% | não |
| S048 | 45 | 29 | 64,44% | sim |
| S049 | 45 | 31 | 68,89% | sim |
| S050 | 45 | 29 | 64,44% | sim |
| S051 | 45 | 25 | 55,56% | não |
| S052 | 45 | 34 | 75,56% | sim |
| S053 | 45 | 22 | 48,89% | não |
| S054 | 45 | 30 | 66,67% | sim |
| S055 | 45 | 37 | 82,22% | sim |
| S056 | 45 | 27 | 60% | não |
| S057 | 45 | 21 | 46,67% | não |
| S058 | 45 | 23 | 51,11% | não |
| S059 | 45 | 24 | 53,33% | não |
| S060 | 45 | 34 | 75,56% | sim |
| S061 | 45 | 28 | 62,22% | não |
| S062 | 45 | 39 | 86,67% | sim |
| S063 | 45 | 22 | 48,89% | não |
| S064 | 45 | 25 | 55,56% | não |
| S065 | 45 | 30 | 66,67% | sim |
| S066 | 45 | 18 | 40% | não |
| S067 | 45 | 22 | 48,89% | não |
| S068 | 45 | 25 | 55,56% | não |
| S069 | 45 | 28 | 62,22% | não |
| S070 | 45 | 36 | 80% | sim |
| S071 | 45 | 32 | 71,11% | sim |
| S072 | 45 | 43 | 95,56% | sim |
| S073 | 45 | 29 | 64,44% | sim |
| S074 | 45 | 20 | 44,44% | não |
| S075 | 45 | 31 | 68,89% | sim |
| S076 | 45 | 23 | 51,11% | não |
| S077 | 45 | 25 | 55,56% | não |
| S078 | 45 | 21 | 46,67% | não |
| S079 | 45 | 27 | 60% | não |
| S080 | 45 | 26 | 57,78% | não |
| S081 | 45 | 22 | 48,89% | não |
| S082 | 45 | 22 | 48,89% | não |
| S083 | 45 | 26 | 57,78% | não |
| S084 | 45 | 25 | 55,56% | não |
| S085 | 45 | 39 | 86,67% | sim |
| S086 | 45 | 22 | 48,89% | não |
| S087 | 45 | 24 | 53,33% | não |
| S089 | 45 | 29 | 64,44% | sim |
| S090 | 45 | 23 | 51,11% | não |
| S091 | 45 | 28 | 62,22% | não |
| S093 | 45 | 39 | 86,67% | sim |
| S094 | 45 | 34 | 75,56% | sim |
| S095 | 45 | 25 | 55,56% | não |
| S096 | 45 | 29 | 64,44% | sim |
| S097 | 45 | 22 | 48,89% | não |
| S098 | 45 | 23 | 51,11% | não |
| S099 | 45 | 22 | 48,89% | não |
| S101 | 45 | 18 | 40% | não |
| S102 | 45 | 31 | 68,89% | sim |
| S103 | 45 | 30 | 66,67% | sim |
| S104 | 42 | 20 | 47,62% | não |
| S105 | 45 | 24 | 53,33% | não |
| S106 | 45 | 25 | 55,56% | não |
| S107 | 45 | 28 | 62,22% | não |
| S108 | 45 | 38 | 84,44% | sim |
| S109 | 45 | 22 | 48,89% | não |
