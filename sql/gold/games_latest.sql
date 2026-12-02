CREATE VIEW rawg_gold.games_latest AS
SELECT
  game_id
, name
, slug
, release_date
, release_year
, rating
, rating_top
, ratings_count
, reviews_count
, metacritic
, added
, playtime
, status_beaten
, status_dropped
, status_owned
, status_playing
, status_toplay
, status_yet
, ratings_exceptional
, ratings_recommended
, ratings_meh
, ratings_skip
, is_free_to_play
, updated_at
, ingested_at
, dt snapshot_dt
FROM
  (
   SELECT
     g.*
   , ROW_NUMBER() OVER (PARTITION BY game_id ORDER BY ingested_at DESC, dt DESC) ordem
   FROM
     rawg_silver.games g
)  jogos_ordenados
WHERE (ordem = 1);
