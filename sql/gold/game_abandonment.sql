CREATE VIEW rawg_gold.game_abandonment AS
SELECT
  game_id
, name
, COALESCE(added, 0) total_adicoes
, COALESCE(status_beaten, 0) concluidos
, COALESCE(status_dropped, 0) abandonados
, ROUND(((1E2 * COALESCE(status_dropped, 0)) / NULLIF(COALESCE(added, 0), 0)), 2) percentual_abandono
FROM
  rawg_gold.games_latest;
