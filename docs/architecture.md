# Arquitetura técnica — RAWG Game Analytics

## 1. Visão geral

O RAWG Game Analytics é um pipeline de Engenharia de Dados em lote, implementado na AWS, que coleta dados da API RAWG, processa informações sobre jogos eletrônicos e disponibiliza indicadores analíticos por meio de consultas SQL e um dashboard interativo.

A arquitetura segue o modelo **Bronze → Silver → Gold**, separando a ingestão, o tratamento e o consumo dos dados.

**Tecnologias:** Python, AWS Lambda, Amazon S3, AWS Glue, PySpark, AWS Step Functions, EventBridge Scheduler, EventBridge Rules, Amazon SNS, Amazon Athena, Streamlit, Plotly e pytest.

## 2. Fluxo de processamento

O pipeline é executado diariamente às 08h, no fuso `America/Sao_Paulo`.

1. **EventBridge Scheduler:** inicia automáticamente a máquina de estados.
2. **AWS Step Functions:** coordena as etapas de coleta, transformação e atualização do catálogo.
3. **AWS Lambda:** consulta a API RAWG e salva os dados brutos no Amazon S3.
4. **AWS Glue (PySpark):** transforma os dados de jogos, gêneros e desenvolvedoras em arquivos Parquet.
5. **Glue Data Catalog e Athena:** registram as partições e disponibilizam tabelas e views SQL.
6. **Streamlit e Plotly:** apresentam os resultados em um dashboard local.

O diagrama de arquitetura está disponível no [README principal](../README.md).

## 3. Organização das camadas

### Bronze — Ingestão

A camada Bronze preserva as respostas da RAWG em arquivos JSON Lines (`.jsonl`) no Amazon S3.

A coleta utiliza duas páginas de até 40 jogos, ordenados por quantidade de adições às bibliotecas RAWG.

Os detalhes individuais são coletados incrementalmente. Para isso, a aplicação mantém um arquivo de controle no S3, `control/rawg/details_state.json`, registrando a última versão conhecida de cada jogo.

Quando o campo `updated` de um jogo muda, seus detalhes são candidatos a uma nova coleta.

Essa estratégia reduz requisições desnecessárias à API, enquanto a lista principal continua sendo coletada diariamente.

### Silver — Transformação

A camada Silver utiliza AWS Glue com PySpark para converter os dados brutos em arquivos **Parquet com compressão Snappy**.

São produzidos três conjuntos:

| Conjunto | Conteúdo |
|---|---|
| `games` | Informações e métricas individuais dos jogos |
| `game_genres` | Relacionamentos entre jogos e gêneros |
| `game_developers` | Relacionamentos entre jogos e desenvolvedoras |

Os dados de jogos e gêneros são processados por data de ingestão (`dt`), com deduplicação por jogo e data.

Cada execução sobrescreve apenas a partição correspondente, preservando os arquivos das demais datas.

A transformação de desenvolvedoras segue uma abordagem diferente: consulta o histórico de detalhes da Bronze, seleciona o registro mais recente de cada jogo e recria um snapshot consolidado.

### Gold — Análises

A camada Gold é composta principalmente por **views SQL no Amazon Athena**, sem materialização completa em Parquet.

As consultas permitem analisar:

- Popularidade dos jogos a partir de adições às bibliotecas RAWG.
- Proporção de registros marcados como abandonados.
- Rankings de gêneros e desenvolvedoras.
- Comparações entre jogos gratuitos, pagos e mistos.

A classificação de monetização é complementada por um arquivo CSV de referência, mantido separadamente no S3.

## 4. Decisões de arquitetura

| Decisão | Justificativa |
|---|---|
| AWS Lambda para ingestão | Adequada à execução periódica de requisições HTTP, sem necessidade de manter um servidor |
| Amazon S3 como Data Lake | Separação entre armazenamento e processamento, com organização por camadas |
| JSONL na Bronze | Preservação dos registros brutos em formato simples para reprocessamento |
| AWS Glue e PySpark | Transformações estruturadas e possibilidade de expansão do volume de dados |
| Parquet na Silver | Armazenamento colunar, compressão e leitura eficiente pelo Athena |
| Step Functions | Orquestração explícita das dependências entre as etapas |
| Athena na Gold | Consultas SQL diretamente no S3, sem manter um banco analítico provisionado |
| Streamlit no dashboard | Interface interativa em Python, integrada às consultas do Athena |

A escolha por serviços gerenciados reduz a necessidade de administrar servidores, embora não elimine custos de processamento, armazenamento e consultas.

## 5. Tratamento de falhas e consistência

A ingestão utiliza requisições HTTP com timeout de 30 segundos e tentativas automáticas para determinados erros temporários, incluindo HTTP 429 e respostas 5xx configuradas.

Falhas isoladas na coleta de detalhes são registradas sem necessariamente interromper a coleta dos demais jogos. O estado incremental é atualizado apenas para detalhes obtidos com sucesso.

A Step Functions verifica se a Lambda retornou uma lista válida e não vazia antes de iniciar a transformação Silver.

As partições de jogos e gêneros são atualizadas por meio de consultas `MSCK REPAIR TABLE` no Athena.

O monitoramento utiliza EventBridge para identificar execuções
da Step Functions com status `FAILED`, `TIMED_OUT` ou `ABORTED`,
encaminhando notificações por Amazon SNS.

O script `scripts/configure_failure_alerts.py` configura os alertas.
Foram validados o filtro, a regra habilitada, o destino SNS
e o envio manual de notificações.

O disparo automático após uma falha real ainda não foi testado.
A entrega de eventos e best effort.

O projeto possui 15 testes automatizados com pytest e CI
pelo GitHub Actions. A qualidade Gold tambem e verificada
por `scripts/check_gold_quality.py`.

## 6. Validação de ponta a ponta

Em 08/12/2026, foram verificadas cinco execuções diárias consecutivas da Step Functions com status `SUCCEEDED`.

As consultas realizadas no Athena confirmaram:

| Indicador | Resultado |
|---|---:|
| Jogos na coleta analisada | 80 |
| Relações jogo–gênero | 191 |
| Relações jogo–desenvolvedora | 158 |
| Gêneros presentes | 14 |
| Desenvolvedoras no ranking | 105 |
| Jogos classificados por monetização | 77 |

Também foram verificadas a criação dos arquivos Bronze e Silver, as partições do Glue Data Catalog e as views analíticas utilizadas pelo dashboard.

Esses resultados representam a amostra e a data verificadas, não o catálogo completo da RAWG.

## 7. Segurança e controle de custos

A infraestrutura utiliza serviços AWS gerenciados, com permissões IAM para acesso aos recursos necessários.

Credenciais AWS e a chave da API RAWG não devem ser armazenadas diretamente no código versionado.

Foram adotadas medidas adicionais de controle financeiro:

- Orçamento AWS de US$ 10 mensais, sem descontar créditos promocionais do cálculo.
- Alertas de consumo real em 50% e 80% e alerta de previsão em 100%.
- Retenção de 30 dias para os principais grupos de logs.
- Remoção de recursos antigos e não utilizados da conta AWS.

O dashboard permanece local para evitar a exposição desnecessária de credenciais e a criação de infraestrutura pública adicional.

## 8. Limitações e próximos passos

O pipeline está funcional, mas apresenta limitações importantes:

- A coleta trabalha com uma amostra limitada de jogos populares.
- A classificação de monetização ainda exige manutenção manual.
- As métricas de popularidade e abandono representam registros da RAWG, não usuários únicos ou churn real.
- A infraestrutura está parcialmente documentada em arquivos de configuração, mas ainda não é inteiramente provisionada por código.
- O projeto possui testes automatizados e CI, mas ainda nao possui deploy automatizado.

As próximas melhorias incluem Terraform, ampliação das analises, recuperação automática de falhas e publicação segura do dashboard.

## 9. Conclusão

O RAWG Game Analytics demonstra a implementação e a operação de um pipeline de dados em lote, integrando ingestão incremental, processamento distribuído, armazenamento em Data Lake, modelagem analítica e visualização.

Além da construção do fluxo, o projeto contempla validação operacional, controle de custos e documentação das decisões arquiteturais, aproximando a implementação de práticas utilizadas em ambientes reais de Engenharia de Dados.