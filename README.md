# ![Triagem de URLs de phishing](docs/img/cover.svg)

[![Testes e Docker](https://github.com/JoaoNevesdeSiqueira/phishing-url-detector/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/JoaoNevesdeSiqueira/phishing-url-detector/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/Python-3.13-24557c) [![MIT](https://img.shields.io/badge/código-MIT-28765b)](LICENSE) · [English](README.en.md) · [Ficha do modelo](MODEL_CARD.md)

Uma API local para estudar quais sinais de uma URL levam um classificador a recomendar revisão. A análise usa somente texto. Não abre o endereço, consulta DNS ou baixa a página.

**Limite de uso** — a floresta deixou passar 6.027 dos 16.005 casos de phishing no teste. Use para estudo e triagem humana. Um resultado baixo não garante segurança.

![Demonstração com o endereço de exemplo e três contribuições](docs/img/demo.png)

A captura mostra um falso positivo ilustrativo. O endereço de exemplo recebeu 0,802, acima do limite de revisão de 0,50. A presença de um alerta por si só não comprova fraude.

## Rodar a demonstração

Com [uv](https://docs.astral.sh/uv/), execute na raiz do projeto.

```sh
uv run --locked --no-dev uvicorn src.api:app --host 127.0.0.1 --port 8525 --no-access-log
```

Abra a [interface local](http://127.0.0.1:8525/), o [Swagger](http://127.0.0.1:8525/docs) ou o [OpenAPI](http://127.0.0.1:8525/openapi.json). Não é necessário criar conta ou treinar o modelo. Para usar Docker, encerre o processo local na mesma porta e rode `docker compose up --build`. Para encerrar, use `docker compose down`.

## Contrato HTTP

- `GET /health` devolve o estado da API e a versão.
- `POST /analyze` recebe um objeto JSON com um único campo `url`, de até 4.096 caracteres, com esquema HTTP ou HTTPS. Um corpo inválido recebe HTTP 422.

Exemplo fictício em PowerShell

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8525/analyze -ContentType application/json -Body '{"url":"https://example.org/"}'
```

O campo `score` é um índice de 0 a 1 sem calibração. Quando ele alcança `threshold`, o campo `review` fica verdadeiro. Cada item de `reasons` identifica um atributo, sua descrição e a contribuição com sinal. O retorno inclui os três maiores efeitos absolutos, portanto sua soma não reconstrói o índice completo.

A URL segue no corpo do pedido para a API local. A aplicação não grava esse valor, nem o devolve nas respostas. Evite credenciais, links privados e dados pessoais. A interface principal funciona sem serviços externos. A página Swagger usa recursos de um CDN.

## Avaliação reproduzível

Fonte — Arvind Prasad e Shalini Chandra, [PhiUSIIL Phishing URL, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/967/phiusiil%2Bphishing%2Burl%2Bdataset), 2024, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O projeto extrai novos atributos a partir de URL e usa apenas a coluna label como alvo, invertida para definir phishing como positivo. O modelo e o relatório derivam dessa transformação. O [código tem licença MIT](LICENSE).

Dos 235.795 registros, 425 eram repetições exatas da URL e 9 endereços de phishing foram rejeitados na leitura. O treino ficou com 192.343 linhas e o teste com 43.018. A divisão sorteia 20% dos grupos de domínio com semente 42. Nenhum dos 35.102 grupos do teste aparece nos 140.406 grupos de treino.

| Modelo | Precisão | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|
| Regressão logística | 90,93% | 62,25% | 73,90% | 0,8987 |
| Floresta aleatória | 91,03% | 62,34% | 74,00% | 0,8617 |

Com limite fixo de 0,50, a floresta teve 15 falsos negativos e 11 falsos positivos a menos. A diferença de F1 foi pequena. A regressão obteve melhor ROC-AUC. Uma única divisão não comprova superioridade geral.

| Matriz de confusão | Negativos corretos | Falsos positivos | Falsos negativos | Positivos corretos |
|---|---:|---:|---:|---:|
| Regressão | 26.019 | 994 | 6.042 | 9.963 |
| Floresta | 26.030 | 983 | 6.027 | 9.978 |

A API usa a floresta para mostrar o efeito dos caminhos de decisão. Um falso negativo deixa de recomendar revisão. Um falso positivo gera trabalho desnecessário. A [ficha](MODEL_CARD.md) detalha o efeito de domínios repetidos, as importâncias e as limitações. Consulte também os [resultados numéricos](reports/metrics.json).

## Arquitetura

```mermaid
flowchart LR
  A[ZIP da UCI] --> B[SHA-256 e leitura de CSV]
  B --> C[14 atributos locais]
  C --> D[Divisão por domínio]
  D --> E[Regressão e floresta]
  E --> F[Métricas]
  E --> G[Árvores em JSON]
  G --> H[FastAPI]
  I[Formulário] --> H
  H --> J[Índice e três contribuições]
```

```mermaid
classDiagram
  class Address {
    string url
  }
  class Analysis {
    float score
    bool review
    float threshold
  }
  class Reason {
    string feature
    string description
    float contribution
  }
  Address --> Analysis : inferência
  Analysis "1" *-- "3" Reason
```

O scikit-learn treina os modelos e o FastAPI valida as entradas. A exportação em JSON dispensa scikit-learn e a desserialização de objetos Python no servidor. Isso exige manter a travessia das árvores compatível. O treino verifica a equivalência em todas as linhas de teste. A lista de sufixos vem empacotada no tldextract, sem atualização de rede durante a inferência.

## Reconstruir e testar

```sh
uv sync --locked
uv run python -m src.train
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=src --cov-report=term --cov-report=xml --cov-fail-under=70
```

O treino baixa o ZIP da UCI na primeira execução, confere o hash e atualiza o relatório e o modelo. Reinicie a API para carregar os novos dados. Os testes usam casos sintéticos e o modelo versionado. A medição local com Python 3.13.18 no Windows registrou 26 testes aprovados e cobertura de 92,23% em src. O [fluxo de CI](.github/workflows/ci.yml) inclui um teste HTTP em contêiner.

## Próximas melhorias

1. Avaliar uma base independente, mais recente e com tráfego em português.
2. Separar uma validação interna por domínio para calibrar o índice e escolher um limite com orçamento de alertas.

[João Pedro Neves de Siqueira](https://github.com/JoaoNevesdeSiqueira)
