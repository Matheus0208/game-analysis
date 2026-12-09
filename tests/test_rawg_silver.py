
import pytest
from pyspark.sql import SparkSession

from transformation.rawg_silver_incremental import (
    BRONZE_SCHEMA,
    montar_tabelas,
)


@pytest.fixture(scope="module")
def spark():
    session = (
        SparkSession.builder
        .master("local[2]")
        .appName("rawg-silver-tests")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    session.sparkContext.setLogLevel("ERROR")

    yield session
    session.stop()


def criar_bronze(spark, registros):
    return spark.createDataFrame(
        registros,
        schema=BRONZE_SCHEMA,
    )


def test_mantem_versao_mais_recente(spark):
    registros = [
        {
            "id": 10,
            "name": "Versao antiga",
            "_ingest_at": "2026-12-09T08:00:00+00:00",
            "genres": [{"id": 1, "name": "RPG", "slug": "rpg"}],
        },
        {
            "id": 10,
            "name": "Versao nova",
            "_ingest_at": "2026-12-09T10:00:00+00:00",
            "genres": [
                {"id": 2, "name": "Action", "slug": "action"}
            ],
        },
    ]

    games, genres = montar_tabelas(
        criar_bronze(spark, registros)
    )

    jogos = games.collect()
    assert len(jogos) == 1
    assert jogos[0]["name"] == "Versao nova"

    ids_generos = {r["genre_id"] for r in genres.collect()}
    assert ids_generos == {2}


def test_rejeita_jogo_sem_id(spark):
    bronze = criar_bronze(spark, [
        {
            "id": None,
            "name": "Jogo invalido",
            "_ingest_at": "2026-12-09T10:00:00+00:00",
        }
    ])

    with pytest.raises(ValueError, match="sem ID"):
        montar_tabelas(bronze)


def test_rejeita_data_invalida(spark):
    bronze = criar_bronze(spark, [
        {
            "id": 20,
            "name": "Jogo sem data",
            "_ingest_at": "data-invalida",
        }
    ])

    with pytest.raises(ValueError, match="data de ingestão"):
        montar_tabelas(bronze)


def test_remove_generos_duplicados(spark):
    bronze = criar_bronze(spark, [
        {
            "id": 30,
            "name": "Jogo de teste",
            "_ingest_at": "2026-12-09T10:00:00+00:00",
            "genres": [
                {"id": 1, "name": "RPG", "slug": "rpg"},
                {"id": 1, "name": "RPG", "slug": "rpg"},
                {"id": 2, "name": "Action", "slug": "action"},
                {"id": None, "name": "Invalido", "slug": None},
            ],
        }
    ])

    _, genres = montar_tabelas(bronze)

    ids = sorted(r["genre_id"] for r in genres.collect())

    assert ids == [1, 2]


def test_transforma_metricas_corretamente(spark):
    bronze = criar_bronze(spark, [
        {
            "id": 40,
            "name": "Jogo gratuito",
            "_ingest_at": "2026-12-09T10:00:00+00:00",
            "released": "2020-05-15",
            "rating": 4.5,
            "added": 100,
            "added_by_status": {
                "beaten": 15,
                "dropped": 5,
            },
            "ratings": [
                {"title": "exceptional", "count": 30},
                {"title": "recommended", "count": 20},
            ],
            "tags": [{"slug": "free-to-play"}],
        }
    ])

    games, _ = montar_tabelas(bronze)
    jogo = games.first()

    assert jogo["release_year"] == 2020
    assert jogo["status_beaten"] == 15
    assert jogo["status_dropped"] == 5
    assert jogo["status_playing"] == 0
    assert jogo["ratings_exceptional"] == 30
    assert jogo["ratings_recommended"] == 20
    assert jogo["ratings_meh"] == 0
    assert jogo["is_free_to_play"] is True
