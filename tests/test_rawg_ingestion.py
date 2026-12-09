
from unittest.mock import Mock

import pytest

from ingestion.rawg import app as rawg


@pytest.fixture
def games():
    return [
        {"id": 101, "updated": "2026-12-01"},
        {"id": 202, "updated": "2026-12-02"},
    ]


def test_jogos_novos_sao_selecionados(games):
    state = {}

    result = rawg.select_games_for_details(games, state, limit=10)

    assert len(result) == 2


def test_jogos_processados_sao_ignorados(games):
    state = {
        "101": "2026-12-01",
        "202": "2026-12-02",
    }

    result = rawg.select_games_for_details(games, state, limit=10)

    assert result == []


def test_jogo_atualizado_e_selecionado(games):
    state = {
        "101": "2026-11-20",
        "202": "2026-12-02",
    }

    result = rawg.select_games_for_details(games, state, limit=10)

    assert len(result) == 1
    assert result[0]["id"] == 101


def test_limite_de_detalhes(games):
    result = rawg.select_games_for_details(games, {}, limit=1)

    assert len(result) == 1
    assert result[0]["id"] == 101


def test_erro_http_da_rawg():
    session = Mock()
    session.get.return_value.status_code = 503

    with pytest.raises(rawg.RawgError, match="503"):
        rawg.rawg_get_json(
            session,
            "/games",
            {"key": "fake-key"},
        )

    session.get.assert_called_once_with(
        "https://api.rawg.io/api/games",
        params={"key": "fake-key"},
        timeout=30,
    )


def test_resposta_valida_da_rawg():
    session = Mock()
    session.get.return_value.status_code = 200
    session.get.return_value.json.return_value = {
        "results": [{"id": 101}]
    }

    result = rawg.rawg_get_json(
        session,
        "/games",
        {"key": "fake-key"},
    )

    assert result["results"][0]["id"] == 101
