CREATE VIEW rawg_gold.dashboard_games AS
SELECT
  g.game_id
, g.name
, g.release_year
, g.snapshot_dt
, g.rating nota_rawg
, g.metacritic nota_metacritic
, COALESCE(g.added, 0) total_adicoes
, COALESCE(g.ratings_count, 0) total_avaliacoes
, COALESCE(g.status_dropped, 0) abandonos
, ROUND(((1E2 * COALESCE(g.status_dropped, 0)) / NULLIF(COALESCE(g.added, 0), 0)), 2) percentual_abandono
, COALESCE(m.monetization_type, 'nao_classificado') monetization_type
FROM
  (rawg_gold.games_latest g
LEFT JOIN rawg_gold.game_monetization m ON (g.game_id = m.game_id));
