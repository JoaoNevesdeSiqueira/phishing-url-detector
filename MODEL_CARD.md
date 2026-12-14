# Ficha do modelo de triagem

## Uso previsto

Experimento educacional de classificação binária. O classificador avalia padrões textuais. Ele desconhece o conteúdo da página, a reputação do endereço, a identidade do remetente e eventuais redirecionamentos. Não o use para bloquear, liberar ou certificar links automaticamente.

## Dados e método

[PhiUSIIL, UCI](https://archive.ics.uci.edu/dataset/967/phiusiil%2Bphishing%2Burl%2Bdataset), de Prasad e Chandra, sob CC BY 4.0. A classe original 0 vira phishing positivo. O treino usa 84.506 casos positivos, e o teste, 16.005. A exclusão de nove entradas inválidas afeta apenas a classe positiva. O relatório descreve as entradas aceitas.

O agrupamento normaliza nomes internacionais em IDNA e usa domínio registrável com sufixos públicos. Os subdomínios de provedores com sufixos privados permanecem juntos. Para sufixos desconhecidos, são usados os dois últimos rótulos. Endereços IP são normalizados. É possível que organizações distintas compartilhem um grupo ou que uma campanha atravesse vários domínios. A separação não é cronológica.

A referência combina padronização e regressão logística. A floresta usa 64 árvores, profundidade máxima 10 e mínimo de 25 exemplos por folha. Ambas usam o mesmo teste e limite 0,50. Consulte as [matrizes e métricas](README.md#avaliação-reproduzível).

## Sensibilidade à composição da base

O maior grupo reservado reúne 959 casos positivos. Todos receberam alerta. Ao dar peso 1/n a cada URL de um grupo com n entradas, o recall da floresta cai de 62,34% para **44,05%**. Esse diagnóstico é um recall ponderado por frequência inversa do grupo. As métricas por URL podem favorecer domínios muito repetidos. O teste não representa a frequência real de fraude no navegador de uma pessoa.

## Interpretação

As maiores reduções médias de impureza foram associadas a quantidade de dígitos (29,95%), tamanho da URL (22,32%), níveis de subdomínio (11,58%) e entropia (10,97%). Essas importâncias podem favorecer atributos contínuos e dividir peso entre variáveis correlacionadas.

Na explicação individual, cada árvore parte da fração de positivos na raiz. A diferença entre a fração no filho e no pai é atribuída ao atributo da decisão. A média dessas diferenças, somada ao valor médio das raízes, reconstrói o índice antes de arredondar e limitar a três fatores. Essa decomposição descreve o modelo, sem inferência causal.

## Controles e limites

- Nenhuma URL da base é aberta. O servidor usa um artefato JSON de origem local.
- Diferença absoluta máxima entre a travessia exportada e o scikit-learn no teste de 43.018 linhas de atributos extraídos em memória, de 2,22 × 10⁻¹⁶.
- A avaliação é de uma única divisão. Não há validação prospectiva, garantia de calibração ou medida específica para o Brasil.
- Antes de qualquer uso operacional, medir erros por período e fonte, testar mudança de distribuição e definir revisão humana.
