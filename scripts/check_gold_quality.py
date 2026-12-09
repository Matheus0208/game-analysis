
import os
import sys
import time
from pathlib import Path

import boto3


REGION = os.getenv("AWS_REGION", "us-east-1")
OUTPUT = os.getenv(
    "ATHENA_OUTPUT",
    "s3://amzn-s3-games/athena-results/",
)

SQL_FILE = (
    Path(__file__).resolve().parents[1]
    / "sql"
    / "quality"
    / "gold_integrity.sql"
)


def main():
    sql = SQL_FILE.read_text(encoding="utf-8-sig").strip()
    athena = boto3.client("athena", region_name=REGION)

    response = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": "rawg_gold"},
        ResultConfiguration={"OutputLocation": OUTPUT},
        WorkGroup="primary",
    )
    query_id = response["QueryExecutionId"]

    deadline = time.monotonic() + 120

    while time.monotonic() < deadline:
        execution = athena.get_query_execution(
            QueryExecutionId=query_id
        )["QueryExecution"]

        state = execution["Status"]["State"]

        if state == "SUCCEEDED":
            break

        if state in ("FAILED", "CANCELLED"):
            reason = execution["Status"].get(
                "StateChangeReason", "Sem detalhes"
            )
            raise RuntimeError(f"Consulta {state}: {reason}")

        time.sleep(2)
    else:
        raise TimeoutError("Consulta Athena excedeu o tempo limite.")

    rows = athena.get_query_results(
        QueryExecutionId=query_id
    )["ResultSet"]["Rows"]

    if len(rows) < 2:
        raise ValueError("A consulta não retornou resultados.")

    columns = [
        item["VarCharValue"] for item in rows[0]["Data"]
    ]
    values = [
        int(item["VarCharValue"]) for item in rows[1]["Data"]
    ]

    metrics = dict(zip(columns, values))

    print("\nVALIDAÇÃO DE QUALIDADE — RAWG GOLD\n")

    for name, value in metrics.items():
        print(f"{name}: {value}")

    valid = (
        metrics["total_jogos"] > 0
        and metrics["total_jogos"] == metrics["jogos_unicos"]
        and metrics["jogos_invalidos"] == 0
        and metrics["generos_duplicados"] == 0
        and metrics["metricas_invalidas"] == 0
    )

    if valid:
        print("\nAPROVADO: todas as verificações passaram.")
        return 0

    print("\nREPROVADO: inconsistências identificadas.")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"\nERRO: {exc}", file=sys.stderr)
        sys.exit(1)
