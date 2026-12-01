# Dashboard RAWG — Streamlit + Plotly + Athena

Dashboard local para o projeto `game-analysis`. Não cria novos recursos AWS; consulta views `rawg_gold` pelo Athena. Os serviços AWS de consulta, armazenamento e transformação continuam sujeitos às respectivas cobranças.

## Pré-requisito: criar a view consolidada

No editor do **Amazon Athena** (`us-east-1`), execute `dashboard/sql/create_dashboard_games.sql`.

Confirme:

```sql
SELECT COUNT(*) AS total_registros,
       COUNT(DISTINCT game_id) AS jogos_unicos,
       COUNT_IF(monetization_type = 'nao_classificado') AS pendentes
FROM rawg_gold.dashboard_games;
```

Para a base validada em 01/12/2026, espera-se **80 / 80 / 3**. Se a ingestão já acrescentou jogos, os números podem mudar.

## Instalação (PowerShell, raiz do repositório)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\dashboard\requirements.txt
aws sts get-caller-identity
.\.venv\Scripts\python.exe -m streamlit run .\dashboard\app.py
```

O Streamlit deve abrir o endereço `http://localhost:8501`.

O app usa as credenciais AWS que já funcionam no seu AWS CLI. **Não coloque AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY no código nem no GitHub.**

## Como funciona

- `dashboard_games`: jogos com uma linha por `game_id` e classificação de monetização.
- `genre_ranking`: classificação de gêneros, sem filtros de jogos (view agregada).
- `developer_ranking`: classificação de desenvolvedoras, sem filtros de jogos (view agregada).
- Caches por uma hora (`st.cache_data(ttl=3600)`), com botão para atualizar manualmente.
- `OutputLocation` Athena: `s3://amzn-s3-games/athena-results/`; workgroup `primary`.
- Os filtros de texto, ano e monetização são feitos sobre os dados já baixados, sem novas consultas ao Athena.
- Os números mostrados são da amostra coletada e classificação por plataforma, não do universo total da RAWG.

## Configuração opcional por variáveis de ambiente

```powershell
$env:AWS_REGION = 'us-east-1'
$env:ATHENA_WORKGROUP = 'primary'
$env:ATHENA_OUTPUT = 's3://amzn-s3-games/athena-results/'
```

Se tiver um perfil CLI nomeado, antes de iniciar:

```powershell
$env:AWS_PROFILE = 'nome-do-perfil'
```

## Erros comuns

- **Table not found:** execute o arquivo SQL, verifique o banco `rawg_gold` e sua região.
- **AccessDenied:** valide a identidade AWS, `athena:StartQueryExecution`, `athena:GetQueryExecution`, `athena:GetQueryResults`, permissões de leitura no Glue Data Catalog e S3 (resultados/Parquet).
- **No output location provided:** confirme a variável `ATHENA_OUTPUT`.
- **Nenhum jogo:** confirme se `games_latest` possui dados no Athena.

O ranking de abandono representa `status_dropped / added` e não churn real dos jogadores. A classificação de monetização deve ser mantida quando novos jogos entrarem na base.
