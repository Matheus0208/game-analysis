CREATE VIEW rawg_gold.game_popularity AS
SELECT
  game_id
, name
, COALESCE(added, 0) total_adicoes
, COALESCE(ratings_count, 0) total_avaliacoes
, rating nota_rawg
, metacritic nota_metacritic
, snapshot_dt
FROM
  rawg_gold.games_latest;
