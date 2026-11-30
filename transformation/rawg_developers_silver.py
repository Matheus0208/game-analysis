"""Cria um snapshot Silver das desenvolvedoras a partir do historico Bronze RAWG.

Le os arquivos JSONL de detalhes, seleciona a versao mais recente de cada
jogo e gera uma relacao unica entre jogo e desenvolvedora em Parquet.
"""

import argparse

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

DETAILS_SCHEMA = """
    id BIGINT,
    _ingest_at STRING,
    _ingested_at STRING,
    developers ARRAY<STRUCT<id: BIGINT, name: STRING, slug: STRING>>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Prefixo S3 com TODO o historico de details")
    parser.add_argument("--output", required=True, help="Prefixo S3 da tabela Silver de desenvolvedoras")
    args, _ = parser.parse_known_args()

    spark = (
        SparkSession.builder.appName("rawg-developers-silver")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )

    try:
        bronze = (
            spark.read.schema(DETAILS_SCHEMA)
            .option("recursiveFileLookup", "true")
            .json(args.input)
        )

        historico = (
            bronze.withColumn(
                "detail_ingested_at",
                F.coalesce(
                    F.try_to_timestamp("_ingested_at"),
                    F.try_to_timestamp("_ingest_at"),
                ),
            )
            .withColumn("_source_file", F.input_file_name())
        )

        invalidos = historico.filter("id IS NULL OR detail_ingested_at IS NULL").limit(1).count()
        if invalidos:
            raise ValueError("Ha detalhes com ID ou data de ingestao invalidos.")

        janela = Window.partitionBy("id").orderBy(
            F.col("detail_ingested_at").desc(),
            F.col("_source_file").desc(),
        )
        ultimos_detalhes = (
            historico.withColumn("_ordem", F.row_number().over(janela))
            .filter(F.col("_ordem") == 1)
            .drop("_ordem")
        )

        relacoes = (
            ultimos_detalhes.select(
                F.col("id").alias("game_id"),
                "detail_ingested_at",
                F.explode("developers").alias("developer"),
            )
            .select(
                "game_id",
                F.col("developer.id").alias("developer_id"),
                F.col("developer.name").alias("developer_name"),
                F.col("developer.slug").alias("developer_slug"),
                "detail_ingested_at",
            )
            .filter("developer_id IS NOT NULL")
            .dropDuplicates(["game_id", "developer_id"])
        )

        total_jogos = ultimos_detalhes.count()
        total_relacoes = relacoes.count()
        if total_relacoes == 0:
            raise ValueError("Nenhuma desenvolvedora valida encontrada; Silver nao alterada.")

        destino = args.output.rstrip("/") + "/"
        (
            relacoes.write.mode("overwrite")
            .option("compression", "snappy")
            .parquet(destino)
        )
        print(f"Jogos com detalhes: {total_jogos}")
        print(f"Relacoes jogo-desenvolvedora: {total_relacoes}")
        print(f"Snapshot Silver gravado em: {destino}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
