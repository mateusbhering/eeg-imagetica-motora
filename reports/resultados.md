# Resultados

Este relatório é gerado por `python -m eeg_imagetica.modelo`; não o edite à mão.

**Pergunta:** um modelo simples distingue a imaginação de movimento da mão esquerda e da direita em pessoas cujos dados ele nunca viu?

**Resposta:** Resultado preliminar, com apenas 10 participantes. Não há evidência suficiente de que o modelo distinga os dois lados em pessoas que nunca viu: o acerto médio foi de 50%, com intervalo de 95% entre 45,55% e 54,45%, e o acaso é 51,11%. O intervalo não está inteiro acima do acaso.

## Acerto por participante

| Medida | Valor |
|---|---|
| Participantes | 10 |
| Eventos de imaginação | 450 |
| Acerto médio | 50% |
| Intervalo de 95% da média | 45,55% a 54,45% |
| Mediana | 51,11% |
| Desvio padrão entre participantes | 6,22 pontos percentuais |
| Menor e maior acerto | 40% e 57,78% |
| Sempre chutar o lado mais comum do treino | 51,11% |
| Acaso usado na comparação | 51,11% |

![Acerto de cada participante, em ordem crescente, com a média e o acaso](acuracia_por_participante.png)

Individualmente, 0 de 10 participantes tiveram acerto acima do que o acaso explicaria (teste binomial, com limite de 5%). Se o modelo só chutasse, ainda esperaríamos em média até 0,5 resultados assim, por sorte. Por isso, esses testes individuais são exploratórios: não há correção por serem muitos, e os eventos de uma mesma pessoa podem não ser independentes.

## Acertos e erros por lado

| Lado verdadeiro | Previsto: esquerda | Previsto: direita | Acerto |
|---|---|---|---|
| esquerda | 116 | 114 | 50,43% |
| direita | 111 | 109 | 49,55% |

O modelo previu "esquerda" em 50,44% dos eventos.

## Como foi feito

- **Modelo:** CSP com 6 componentes, que combina os canais, seguido de LDA, que separa os dois lados. Os demais parâmetros são os padrões das bibliotecas.
- **Avaliação:** os participantes foram divididos em 5 grupos. Cada grupo foi testado com um modelo treinado só com os outros, então ninguém aparece no treino e no teste ao mesmo tempo.
- **Uma única configuração:** essas escolhas foram fixadas antes de ver qualquer resultado, e nenhuma alternativa foi testada.
- **Intervalo:** é o intervalo t de Student da média entre participantes. A unidade é a pessoa, porque os eventos da mesma pessoa se parecem entre si.
- **Acaso:** é o acerto de sempre chutar o lado mais comum do treino, nas mesmas divisões, e nunca menos de 50%.

## Limitações

- Os treinos das divisões têm pessoas em comum, então os acertos não são totalmente independentes, e o intervalo é aproximado.
- Um acerto acima do acaso não quer dizer que o modelo sirva para uso prático.
- O resultado vale para as condições desta base e pode não se repetir em outras.

## Todos os participantes

| Participante | Eventos | Acertos | Acerto | Acima do acaso no teste individual |
|---|---|---|---|---|
| S001 | 45 | 26 | 57,78% | não |
| S002 | 45 | 22 | 48,89% | não |
| S003 | 45 | 18 | 40% | não |
| S004 | 45 | 22 | 48,89% | não |
| S005 | 45 | 24 | 53,33% | não |
| S006 | 45 | 24 | 53,33% | não |
| S007 | 45 | 20 | 44,44% | não |
| S008 | 45 | 26 | 57,78% | não |
| S009 | 45 | 19 | 42,22% | não |
| S010 | 45 | 24 | 53,33% | não |
