
import io
import json
from datetime import datetime, timezone
from unittest.mock import Mock

from ingestion.rawg import app as rawg


def test_salvar_jsonl_no_s3():
    s3 = Mock()
    data = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    jogos = [{"id": 101, "name": "Jogo A"}]

    chave = rawg.save_jsonl(
        s3,
        "bucket-teste",
        "bronze/rawg/game_list",
        jogos,
        data,
    )

    assert chave == (
        "bronze/rawg/game_list/"
        "dt=2026-12-09/run_20261209T120000.jsonl"
    )

    argumentos = s3.put_object.call_args.kwargs

    assert argumentos["Bucket"] == "bucket-teste"
    assert argumentos["Key"] == chave
    assert argumentos["ContentType"] == "application/x-ndjson"

    registro = json.loads(argumentos["Body"].decode("utf-8"))

    assert registro["id"] == 101
    assert registro["_ingest_at"] == data.isoformat()


def test_salvar_estado_incremental():
    s3 = Mock()
    estado = {"101": "2026-12-01"}

    rawg.save_state(s3, "bucket-teste", estado)

    argumentos = s3.put_object.call_args.kwargs

    assert argumentos["Bucket"] == "bucket-teste"
    assert argumentos["Key"] == rawg.STATE_KEY
    assert json.loads(argumentos["Body"]) == estado


def test_carregar_estado_existente():
    s3 = Mock()
    estado = {"101": "2026-12-01"}

    s3.get_object.return_value = {
        "Body": io.BytesIO(json.dumps(estado).encode("utf-8"))
    }

    resultado = rawg.load_state(s3, "bucket-teste")

    assert resultado == estado

    s3.get_object.assert_called_once_with(
        Bucket="bucket-teste",
        Key=rawg.STATE_KEY,
    )


def test_primeira_execucao_sem_estado():
    class NoSuchKey(Exception):
        pass

    s3 = Mock()
    s3.exceptions.NoSuchKey = NoSuchKey
    s3.get_object.side_effect = NoSuchKey()

    resultado = rawg.load_state(s3, "bucket-teste")

    assert resultado == {}
