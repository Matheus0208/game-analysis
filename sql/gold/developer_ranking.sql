CREATE VIEW rawg_gold.developer_ranking AS
SELECT
  d.developer_id
, d.developer_name
, COUNT(DISTINCT d.game_id) total_jogos
, COUNT(DISTINCT (CASE WHEN (g.ratings_count > 0) THEN d.game_id END)) jogos_avaliados
, ROUND(AVG((CASE WHEN (g.ratings_count > 0) THEN TRY_CAST(g.rating AS DOUBLE) END)), 2) media_rating
, ROUND(AVG((CASE WHEN (g.metacritic > 0) THEN TRY_CAST(g.metacritic AS DOUBLE) END)), 2) media_metacritic
, SUM(COALESCE(g.added, 0)) total_adicoes
FROM
  (rawg_silver.game_developers d
INNER JOIN rawg_gold.games_latest g ON (d.game_id = g.game_id))
GROUP BY d.developer_id, d.developer_name;
