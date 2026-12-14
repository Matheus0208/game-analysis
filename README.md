# 🎮 RAWG Game Analytics | AWS Data Pipeline


[![RAWG - Testes Automatizados](https://github.com/Matheus0208/game-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/Matheus0208/game-analysis/actions/workflows/tests.yml)


Pipeline de **Engenharia de Dados em lote** que coleta informações de jogos da [RAWG](https://rawg.io/apidocs), organiza dados no Amazon S3 e disponibiliza indicadores em um dashboard desenvolvido com **Streamlit + Plotly**.

**Status:** pipeline AWS com execução diária, dashboard Streamlit, 15 testes automatizados com GitHub Actions, validação de qualidade Gold e monitoramento de falhas por EventBridge + SNS. Infraestrutura como código e análises adicionais seguem em desenvolvimento.

## 🎯 Objetivo

Transformar registros de jogos em indicadores para investigar:

- Quais gêneros têm maiores notas médias?
- Quais jogos são mais populares e quais possuem maior proporção de registros marcados como abandonados?
- Quais desenvolvedoras se destacam por quantidade de jogos, avaliações e popularidade?
- Como os jogos classificados como **pagos**, **gratuitos** e **mistos** se comparam?

**Análises futuras:** evolução histórica de popularidade por gênero, divergência entre notas da comunidade e da crítica, e dados de publicadoras.

## 🏗️ Arquitetura implementada

```mermaid
flowchart TD
    EB[EventBridge Scheduler<br/>Diariamente às 08h — America/Sao_Paulo] --> SF[AWS Step Functions]
    SF --> L[AWS Lambda - RAWG API]
    SF -.->|falha de execução| EV[EventBridge Rule]
    EV --> SNS[Amazon SNS - alerta por e-mail]
    L --> B[(S3 Bronze<br/>JSONL: lista e detalhes)]
    B --> G1[AWS Glue — jogos e gêneros]
    G1 --> S1[(S3 Silver<br/>games e game_genres<br/>Parquet por dt)]
    S1 --> A[Glue Data Catalog / Athena<br/>MSCK REPAIR]
    A --> G2[AWS Glue — desenvolvedoras]
    B --> G2
    G2 --> S2[(S3 Silver<br/>game_developers<br/>snapshot Parquet)]
    S1 --> V[Views analíticas Athena<br/>rawg_gold]
    S2 --> V
    R[(CSV de monetização<br/>S3 + Athena)] --> V
    V --> D[Streamlit + Plotly<br/>dashboard local]
```

A Step Functions coordena as tarefas **em sequência**: coleta RAWG → transformação de jogos/gêneros → registro das partições → transformação de desenvolvedoras. Os dados analíticos são consultados por views do Athena; **não existe, por enquanto, uma camada Gold inteiramente materializada em Parquet**.

### Camadas

| Camada | Implementação | Papel |
|---|---|---|
| Bronze | S3, arquivos JSONL de `/games` e `/games/{id}` | Preservar dados brutos e histórico de coletas |
| Silver | Glue PySpark, Parquet no S3 | Tratar tipos, deduplicar e organizar jogos, gêneros e desenvolvedoras |
| Gold | Views SQL no Athena + CSV de referência em S3 | Indicadores e classificação de monetização para consumo analítico |
| Visualização | Streamlit, Plotly e boto3 | Dashboard local com consultas Athena e filtros interativos |

## 📚 Documentação técnica

A documentação detalhada da arquitetura está disponível em:

**[Arquitetura técnica do pipeline](docs/architecture.md)**

O documento apresenta as decisões de engenharia, a organização
das camadas Bronze, Silver e Gold, o processamento incremental,
o tratamento de falhas e as estratégias de controle de custos.

## 🔄 Atualização dos dados

- **Agendamento ativo:** `rawg-pipeline-schedule`, todos os dias às **08:00** no fuso `America/Sao_Paulo`.
- **Orquestração:** máquina `rawg-bronze-silver-pipeline` (AWS Step Functions).
- **Coleta:** lista de jogos da RAWG ordenada por adições, com configuração de **2 páginas de 40 jogos**. O conjunto coletado pode mudar conforme os resultados da API.
- **Detalhes:** `/games/{id}` é consultado de maneira incremental para jogos novos ou atualizados; o controle fica no S3.
- **Silver de jogos/gêneros:** cada execução reprocessa somente a partição `dt` recebida, preservando outras datas.
- **Silver de desenvolvedoras:** lê o histórico de detalhes, mantém o registro mais recente de cada jogo e recria um snapshot Parquet.
- **Athena:** as views `games_latest` e `game_genres_latest` evitam contagens repetidas entre coletas; o dashboard relê as views após expirar o cache ou quando o usuário solicitar atualização.

> Os testes manuais de ponta a ponta passaram, incluindo o Glue de desenvolvedoras. A verificação contínua das execuções agendadas, alertas e recuperações automáticas ainda pode ser ampliada.

## 📊 Modelo analítico

**Tabelas Silver (`rawg_silver`):**

- `games`: dados dos jogos e status, particionados por data de ingestão.
- `game_genres`: relacionamento jogo ↔ gênero, também particionado por data.
- `game_developers`: relacionamento jogo ↔ desenvolvedora, em snapshot não particionado.

**Views e referência Gold (`rawg_gold`):**

| Objeto | Finalidade |
|---|---|
| `games_latest` | Versão mais recente de cada jogo |
| `game_genres_latest` | Gêneros associados à data da versão mais recente do jogo |
| `genre_ranking` | Ranking de gêneros por notas e quantidade de títulos |
| `game_abandonment` | Indicador de marcações de abandono |
| `game_popularity` | Ranking por adições em bibliotecas RAWG |
| `developer_ranking` | Ranking de desenvolvedoras |
| `game_monetization` | Referência externa de monetização, importada de CSV no S3 |
| `monetization_comparison` | Comparação de categorias de monetização |
| `dashboard_games` | Uma linha por jogo para filtros e visualizações |

O arquivo-fonte da classificação está em [`reference/monetization/`](reference/monetization/). A view de consolidação usada no dashboard também está documentada em [`dashboard/sql/create_dashboard_games.sql`](dashboard/sql/create_dashboard_games.sql).

### Definições e cuidados com as métricas

- **Nota RAWG:** média simples das avaliações dos jogos da categoria; não representa a opinião de todos os jogadores.
- **Popularidade (`added`):** quantidade de adições às bibliotecas RAWG, **não usuários únicos**.
- **Abandono registrado:** `100 × status_dropped / added`. É a proporção de registros com status *dropped* em relação às adições, **não uma taxa real de churn**.
- **Monetização:** classificação manual por plataforma (`pago`, `gratuito`, `misto`); títulos sem classificação ficam separados.
- **Gêneros e desenvolvedoras:** um jogo pode participar de vários grupos; os totais de grupos não são mutuamente exclusivos.
- **Amostra:** as análises refletem os títulos coletados pelo pipeline, não todo o catálogo RAWG. As datas de lançamento da amostra não equivalem a uma série histórica representativa do mercado.

### Recorte validado em dezembro de 2026

Na validação inicial, foram encontrados **80 jogos únicos**, **191 relações jogo–gênero** e **158 relações jogo–desenvolvedora**, envolvendo **105 desenvolvedoras**. A classificação externa de monetização contemplava **77 jogos** (68 pagos, 5 gratuitos, 4 mistos), com **3 pendentes**. Esses números são um recorte temporal e podem variar nas próximas coletas.

## 🖥️ Dashboard Streamlit

O dashboard local está em [`dashboard/`](dashboard/) e contém quatro seções:

1. **Visão geral:** quantidade de jogos, nota média, adições e lançamentos por ano.
2. **Popularidade e abandono:** rankings dos títulos da amostra.
3. **Gêneros e desenvolvedoras:** rankings com filtros mínimos de quantidade de jogos.
4. **Monetização:** comparação entre grupos pagos, gratuitos e mistos.

Os filtros por nome, ano e monetização são locais no conjunto carregado. **Os rankings agregados de gêneros e desenvolvedoras exibem a amostra completa e não recebem esses filtros**, como indicado na interface.

### Executar localmente (Windows / PowerShell)

Pré-requisitos: Python, AWS CLI configurado com permissão para consultar Athena, Glue Data Catalog e arquivos necessários no S3; acesso à região `us-east-1`.

```powershell
git clone https://github.com/Matheus0208/game-analysis.git
cd game-analysis
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\dashboard\requirements.txt
aws sts get-caller-identity
.\.venv\Scripts\python.exe -m streamlit run .\dashboard\app.py
```

Abra `http://localhost:8501` caso o navegador não seja aberto automáticamente.

**Importante:** o dashboard exige as views e as tabelas criadas previamente na conta AWS. O repositório **não provisiona automáticamente a infraestrutura**. Se necessário, execute a view de consolidação em `dashboard/sql/create_dashboard_games.sql` no Athena antes de iniciar o app.

Os parâmetros opcionais `AWS_REGION`, `ATHENA_WORKGROUP` e `ATHENA_OUTPUT` são explicados em [`dashboard/README.md`](dashboard/README.md). O cache é de **1 hora**, com atualização manual pela interface.


## 📸 Demonstração do dashboard

O dashboard foi desenvolvido com Streamlit e Plotly, utilizando consultas SQL no Amazon Athena para analisar os dados processados pelo pipeline AWS.

As capturas abaixo apresentam os resultados da coleta de dezembro de 2026.

### Visão geral

Indicadores gerais da amostra, distribuição de monetização e lançamentos por ano.

![Visão geral do dashboard](docs/images/visao-geral.png)

### Popularidade e abandono

Ranking de jogos por adições às bibliotecas RAWG e proporção de registros marcados como abandonados.

![Popularidade e abandono](docs/images/popularidade-abandono.png)

### Gêneros e desenvolvedoras

Comparação das avaliações médias dos gêneros e das desenvolvedoras presentes na amostra.

![Ranking de gêneros e desenvolvedoras](docs/images/generos-desenvolvedoras.png)

### Monetização

Comparação entre jogos gratuitos, pagos e mistos, considerando avaliações e abandono registrado.

![Análise de monetização](docs/images/monetizacao.png)

<details>
<summary>Ver tabelas detalhadas das análises</summary>

**Dados individuais dos jogos**

![Tabela de jogos](docs/images/tabela-jogos.png)

**Dados de gêneros e desenvolvedoras**

![Tabelas detalhadas](docs/images/tabelas-detalhadas.png)

</details>


## 📁 Organização do repositório

```text
game-analysis/
├── ingestion/
│   └── rawg/                      # Ingestão RAWG e AWS Lambda
├── transformation/
│   ├── rawg_silver.py
│   ├── rawg_silver_incremental.py
│   └── rawg_developers_silver.py
├── infra/
│   ├── glue/                      # Configurações dos jobs Glue
│   ├── stepfunctions/             # Definição da máquina de estados
│   └── export-athena-ddl.ps1
├── sql/
│   ├── silver/                    # DDL das 3 tabelas Silver
│   └── gold/                      # DDL das tabelas e views Gold
├── dashboard/
│   ├── app.py                     # Interface Streamlit
│   ├── requirements.txt
│   ├── README.md
│   └── sql/
├── reference/
│   └── monetization/              # Classificação manual dos jogos
├── docs/                          # Documentação complementar
??? tests/                         # Testes automatizados com pytest
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 🔐 Segurança e custos

- Não commitar `.env`, chaves AWS, tokens RAWG ou credenciais presentes em `~/.aws`.
- Usar perfis IAM com permissões mínimas; proteger acessos ao S3, Athena e à execução dos jobs.
- O dashboard é executado localmente e **não exige assinatura do AWS Quick / Quick Sight**.
- AWS Lambda, Glue, S3, Athena, Step Functions e EventBridge podem gerar cobranças conforme o uso. A consulta ao Athena e a execução do Glue têm custos independentes do Streamlit.
- Evitar publicar o aplicativo com credenciais embutidas ou expor uma conta AWS em um serviço de hospedagem pública.

## Monitoramento e qualidade dos dados

O pipeline possui monitoramento de falhas por Amazon EventBridge
e notificações por Amazon SNS.

- **Máquina monitorada:** `rawg-bronze-silver-pipeline`
- **Estados monitorados:** `FAILED`, `TIMED_OUT` e `ABORTED`
- **Notificação:** e-mail via Amazon SNS
- **Configuração:** `scripts/configure_failure_alerts.py`
- **Validação Gold:** `scripts/check_gold_quality.py`
- **Testes automatizados:** 15 testes com pytest e GitHub Actions

A configuração do SNS, o filtro de eventos e o envio manual de
notificações foram validados. A entrega automática após uma falha
real ainda não foi testada.

Erros tratados internamente podem não gerar alertas.
A entrega dos eventos ao EventBridge é do tipo best effort.

## Roadmap

### Implementado
- [x] Ingestão incremental RAWG → S3 Bronze
- [x] Transformações PySpark → S3 Silver
- [x] Catálogo de dados com AWS Glue
- [x] Views analíticas Gold no Amazon Athena
- [x] Orquestração com AWS Step Functions
- [x] Agendamento diário com EventBridge Scheduler
- [x] Dashboard interativo com Streamlit e Plotly
- [x] Versionamento das definições SQL, Glue e Step Functions
- [x] Validação manual das camadas Bronze, Silver e Gold
- [x] Orçamento AWS e alertas de custos configurados

### Próximas melhorias
- [x] Implementar testes automatizados
- [x] Implementar CI com GitHub Actions
- [ ] Provisionar infraestrutura com Terraform ou CloudFormation
- [x] Configurar alertas de falha com EventBridge + SNS
- [x] Adicionar capturas de tela e demonstração do dashboard
- [ ] Expandir análises históricas e de publicadoras
- [ ] Estudar publicação segura do dashboard

## 👨‍💻 Autor

Desenvolvido por **Matheus**. Repositório: [Matheus0208/game-analysis](https://github.com/Matheus0208/game-analysis).

## Infraestrutura como Código — Terraform

O projeto utiliza Terraform para gerenciar parte da infraestrutura AWS existente.

Recursos gerenciados:
- AWS Glue: rawg-silver-prod e rawg-developers-prod
- Amazon EventBridge: regra de monitoramento de falhas e seu target SNS
- Amazon SNS: topico de alertas e politica de acesso

O estado do Terraform e armazenado em um backend remoto Amazon S3,
com versionamento, criptografia e bloqueio de estado.

O Terraform foi adotado por importacao de recursos existentes,
sem recriar ou modificar a infraestrutura de producao.

Escopo da v1.0:
- Pipeline automatizado Bronze, Silver e Gold
- Orquestracao com AWS Step Functions
- Agendamento diario
- Dashboard Streamlit
- 15 testes automatizados
- CI com GitHub Actions
- Monitoramento de falhas via EventBridge e SNS
- Gerenciamento parcial da infraestrutura com Terraform

Limitacoes conhecidas:
- Nem todos os recursos AWS estao gerenciados pelo Terraform.
- O fluxo automatico de alerta ainda nao foi validado por
  uma falha real de ponta a ponta.
- O dashboard e executado localmente.
