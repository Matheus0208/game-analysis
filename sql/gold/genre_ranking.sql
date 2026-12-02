CREATE VIEW rawg_gold.genre_ranking AS
SELECT
  gg.genre_id
, gg.genre_name
, COUNT(DISTINCT gg.game_id) total_jogos
, SUM((CASE WHEN (g.ratings_count > 0) THEN 1 ELSE 0 END)) jogos_avaliados
, ROUND(AVG((CASE WHEN (g.ratings_count > 0) THEN TRY_CAST(g.rating AS DOUBLE) END)), 2) media_rating
, ROUND(AVG(TRY_CAST(g.metacritic AS DOUBLE)), 2) media_metacritic
FROM
  (rawg_gold.games_latest g
INNER JOIN rawg_gold.game_genres_latest gg ON (g.game_id = gg.game_id))
GROUP BY gg.genre_id, gg.genre_name;
