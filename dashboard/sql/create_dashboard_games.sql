CREATE OR REPLACE VIEW rawg_gold.dashboard_games AS
SELECT
    g.game_id,
    g.name,
    g.release_year,
    g.snapshot_dt,
    g.rating AS nota_rawg,
    g.metacritic AS nota_metacritic,
    COALESCE(g.added, 0) AS total_adicoes,
    COALESCE(g.ratings_count, 0) AS total_avaliacoes,
    COALESCE(g.status_dropped, 0) AS abandonos,
    ROUND(
        100.0 * COALESCE(g.status_dropped, 0)
        / NULLIF(COALESCE(g.added, 0), 0),
        2
    ) AS percentual_abandono,
    COALESCE(m.monetization_type, 'nao_classificado') AS monetization_type
FROM rawg_gold.games_latest g
LEFT JOIN rawg_gold.game_monetization m
    ON g.game_id = m.game_id;
