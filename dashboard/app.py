"""Dashboard local RAWG: Streamlit + Plotly + Athena.

Execute na raiz do repositório:
    python -m streamlit run dashboard/app.py

Usa as credenciais AWS locais (AWS CLI / perfil padrão). Não armazene chaves no código.
"""

import os
import time
from typing import Any

import boto3
import pandas as pd
import plotly.express as px
import streamlit as st
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError, PartialCredentialsError

REGION = os.getenv("AWS_REGION", "us-east-1")
WORKGROUP = os.getenv("ATHENA_WORKGROUP", "primary")
OUTPUT = os.getenv("ATHENA_OUTPUT", "s3://amzn-s3-games/athena-results/")
DATABASE = "rawg_gold"

QUERY_GAMES = """
SELECT game_id, name, release_year, snapshot_dt, nota_rawg, nota_metacritic,
       total_adicoes, total_avaliacoes, abandonos, percentual_abandono, monetization_type
FROM rawg_gold.dashboard_games
"""
QUERY_GENRES = """
SELECT genre_name, total_jogos, jogos_avaliados, media_rating, media_metacritic
FROM rawg_gold.genre_ranking
"""
QUERY_DEVELOPERS = """
SELECT developer_name, total_jogos, media_rating, media_metacritic, total_adicoes
FROM rawg_gold.developer_ranking
"""

st.set_page_config(page_title="RAWG | Game Analytics", page_icon="🎮", layout="wide")


def execute_athena(sql: str) -> pd.DataFrame:
    """Executa SELECT no Athena, aguarda término e retorna DataFrame paginado."""
    session = boto3.Session(region_name=REGION)
    athena = session.client("athena")
    response = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": DATABASE, "Catalog": "AwsDataCatalog"},
        ResultConfiguration={"OutputLocation": OUTPUT},
        WorkGroup=WORKGROUP,
    )
    query_id = response["QueryExecutionId"]
    deadline = time.monotonic() + 120
    while True:
        result = athena.get_query_execution(QueryExecutionId=query_id)["QueryExecution"]
        status = result["Status"]["State"]
        if status == "SUCCEEDED":
            break
        if status in {"FAILED", "CANCELLED"}:
            reason = result["Status"].get("StateChangeReason", "Sem detalhe informado")
            raise RuntimeError(f"Consulta Athena {status}: {reason} (ID: {query_id})")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Consulta demorou mais de 120 segundos (ID: {query_id})")
        time.sleep(0.7)

    paginator = athena.get_paginator("get_query_results")
    columns: list[str] = []
    rows: list[list[Any]] = []
    header_pending = True
    for page in paginator.paginate(QueryExecutionId=query_id):
        if not columns:
            columns = [c["Name"] for c in page["ResultSet"]["ResultSetMetadata"]["ColumnInfo"]]
        for row in page["ResultSet"].get("Rows", []):
            if header_pending:
                header_pending = False
                continue
            values = row.get("Data", [])
            rows.append([values[i].get("VarCharValue") if i < len(values) else None for i in range(len(columns))])
    return pd.DataFrame(rows, columns=columns)


@st.cache_data(ttl=3600, show_spinner="Consultando as views no Athena...")
def get_data(dataset: str) -> pd.DataFrame:
    queries = {"games": QUERY_GAMES, "genres": QUERY_GENRES, "developers": QUERY_DEVELOPERS}
    df = execute_athena(queries[dataset])
    numeric = {
        "game_id", "release_year", "nota_rawg", "nota_metacritic", "total_adicoes",
        "total_avaliacoes", "abandonos", "percentual_abandono", "total_jogos",
        "jogos_avaliados", "media_rating", "media_metacritic"
    }
    for col in set(df.columns) & numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def bar(data: pd.DataFrame, x: str, y: str, title: str, suffix: str = "") -> None:
    """Barra horizontal legível, com ordenação por valor."""
    if data.empty:
        st.info("Nenhum registro para os filtros selecionados.")
        return
    fig = px.bar(data.sort_values(x), x=x, y=y, orientation="h", text=x, title=title)
    fig.update_traces(texttemplate=f"%{{text:.2f}}{suffix}" if suffix else "%{text:.2f}", textposition="outside")
    fig.update_layout(margin=dict(l=8, r=46, t=55, b=8), height=max(340, len(data) * 42 + 110))
    st.plotly_chart(fig, use_container_width=True)


st.title("🎮 RAWG | Game Analytics")
st.caption("Projeto AWS: Bronze → Silver → Gold → Dashboard local • Fonte: RAWG • Região us-east-1")

with st.sidebar:
    st.header("Navegação")
    section = st.radio(
        "Escolha uma análise",
        ["Visão geral", "Popularidade e abandono", "Gêneros e desenvolvedoras", "Monetização"],
    )
    st.divider()
    if st.button("🔄 Atualizar dados do Athena", use_container_width=True):
        get_data.clear()
        st.rerun()
    st.caption("Cache de 1 hora. Mudar filtros não faz novas consultas ao Athena.")

try:
    games = get_data("games")
except (BotoCoreError, ClientError, NoCredentialsError, PartialCredentialsError, RuntimeError, TimeoutError) as exc:
    st.error("Não foi possível carregar os dados do Athena.")
    st.code(str(exc))
    st.info("Confira as credenciais AWS, a view rawg_gold.dashboard_games e o caminho de resultados Athena no README.")
    st.stop()

if games.empty:
    st.warning("A view dashboard_games está vazia.")
    st.stop()

names = games["name"].fillna("")
with st.sidebar:
    st.header("Filtros de jogos")
    search = st.text_input("Buscar jogo", placeholder="Ex.: Witcher")
    types = sorted(games["monetization_type"].dropna().unique().tolist())
    selected_types = st.multiselect("Monetização", types, default=types)
    years = sorted(games["release_year"].dropna().astype(int).unique().tolist())
    selected_years = st.multiselect("Ano de lançamento", years, default=years)

filtered = games[
    names.str.contains(search, case=False, na=False, regex=False)
    & games["monetization_type"].isin(selected_types)
    & games["release_year"].isin(selected_years)
].copy()

if section == "Visão geral":
    st.subheader("Visão geral da amostra")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Jogos", f"{filtered['game_id'].nunique():,}".replace(",", "."))
    col2.metric("Nota RAWG média", f"{filtered.loc[filtered['nota_rawg'] > 0, 'nota_rawg'].mean():.2f}" if (filtered['nota_rawg'] > 0).any() else "—")
    col3.metric("Adições registradas", f"{int(filtered['total_adicoes'].sum()):,}".replace(",", "."))
    col4.metric("Última coleta", str(games["snapshot_dt"].max()))
    st.caption("As adições representam registros em bibliotecas RAWG, não usuários únicos.")
    left, right = st.columns(2)
    with left:
        counts = filtered["monetization_type"].value_counts().rename_axis("categoria").reset_index(name="jogos")
        if not counts.empty:
            fig = px.pie(counts, names="categoria", values="jogos", hole=0.5, title="Distribuição por monetização")
            st.plotly_chart(fig, use_container_width=True)
    with right:
        by_year = filtered.dropna(subset=["release_year"]).groupby("release_year", as_index=False).size()
        if not by_year.empty:
            fig = px.bar(by_year, x="release_year", y="size", title="Jogos por ano de lançamento", labels={"size": "Jogos", "release_year": "Ano"})
            st.plotly_chart(fig, use_container_width=True)
    st.dataframe(filtered.sort_values("total_adicoes", ascending=False), use_container_width=True, hide_index=True)

elif section == "Popularidade e abandono":
    st.subheader("Popularidade e abandono registrado")
    left, right = st.columns(2)
    with left:
        popular = filtered.nlargest(10, "total_adicoes")
        bar(popular, "total_adicoes", "name", "Top 10 — adições às bibliotecas RAWG")
    with right:
        abandoned = filtered[filtered["total_adicoes"] >= 100].nlargest(10, "percentual_abandono")
        bar(abandoned, "percentual_abandono", "name", "Top 10 — % marcado como abandonado", "%")
    st.caption("Abandono = status_dropped / added. É uma proporção de registros RAWG, não uma taxa real de churn.")

elif section == "Gêneros e desenvolvedoras":
    st.subheader("Gêneros e desenvolvedoras")
    st.info("Estes rankings refletem a amostra completa. Os filtros de jogos da barra lateral não são aplicados a estas views agregadas.")
    try:
        genres = get_data("genres")
        developers = get_data("developers")
    except (BotoCoreError, ClientError, RuntimeError, TimeoutError) as exc:
        st.error(f"Erro nas views de ranking: {exc}")
        st.stop()
    left, right = st.columns(2)
    with left:
        genre_rank = genres[genres["jogos_avaliados"] >= 3].nlargest(10, "media_rating")
        bar(genre_rank, "media_rating", "genre_name", "Gêneros por nota RAWG média (mín. 3 jogos)")
    with right:
        dev_rank = developers[developers["total_jogos"] >= 2].nlargest(10, "media_rating")
        bar(dev_rank, "media_rating", "developer_name", "Desenvolvedoras por nota (mín. 2 jogos)")
    st.caption("Um jogo pode pertencer a vários gêneros ou desenvolvedoras; os totais não são mutuamente exclusivos.")
    with st.expander("Ver tabelas completas"):
        st.write("Gêneros")
        st.dataframe(genres, hide_index=True, use_container_width=True)
        st.write("Desenvolvedoras")
        st.dataframe(developers, hide_index=True, use_container_width=True)

else:
    st.subheader("Gratuitos x pagos x mistos")
    subset = filtered[filtered["monetization_type"].isin(["gratuito", "pago", "misto"])].copy()
    if subset.empty:
        st.info("Nenhum jogo classificado para comparar.")
    else:
        subset["nota_rawg"] = subset["nota_rawg"].where(subset["nota_rawg"] > 0)
        subset["nota_metacritic"] = subset["nota_metacritic"].where(subset["nota_metacritic"] > 0)
        summary = subset.groupby("monetization_type", as_index=False).agg(
            jogos=("game_id", "nunique"),
            nota_media_rawg=("nota_rawg", "mean"),
            nota_media_metacritic=("nota_metacritic", "mean"),
            adicoes_medias=("total_adicoes", "mean"),
            total_adicoes=("total_adicoes", "sum"),
            total_abandonos=("abandonos", "sum"),
        )
        summary["pct_abandono_registrado"] = (
            100 * summary["total_abandonos"] / summary["total_adicoes"].replace(0, float("nan"))
        ).round(2)
        summary["nota_media_rawg"] = summary["nota_media_rawg"].round(2)
        summary["nota_media_metacritic"] = summary["nota_media_metacritic"].round(2)
        st.dataframe(summary, hide_index=True, use_container_width=True)
        left, right = st.columns(2)
        with left:
            fig = px.bar(summary, x="monetization_type", y="nota_media_rawg", title="Nota média RAWG", text_auto=".2f", labels={"monetization_type": "Tipo", "nota_media_rawg": "Nota"})
            fig.update_yaxes(range=[0, 5])
            st.plotly_chart(fig, use_container_width=True)
        with right:
            fig = px.bar(summary, x="monetization_type", y="pct_abandono_registrado", title="Abandono registrado (%)", text_auto=".2f", labels={"monetization_type": "Tipo", "pct_abandono_registrado": "%"})
            st.plotly_chart(fig, use_container_width=True)
    missing = int((games["monetization_type"] == "nao_classificado").sum())
    st.caption(f"Classificação de monetização manual por plataforma. {missing} jogo(s) sem classificação na base completa. Grupos pequenos não permitem generalização.")

st.divider()
st.caption("Atualizações da Silver aparecem nas views Gold; o dashboard consulta novamente após expirar o cache ou ao clicar em 'Atualizar dados'.")
