CREATE VIEW rawg_gold.game_genres_latest AS
SELECT
  gg.game_id
, gg.genre_id
, gg.genre_name
, gg.genre_slug
FROM
  (rawg_silver.game_genres gg
INNER JOIN rawg_gold.games_latest g ON ((gg.game_id = g.game_id) AND (gg.dt = g.snapshot_dt)));
