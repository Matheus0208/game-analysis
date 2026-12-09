SELECT
    (SELECT COUNT(*)
     FROM rawg_gold.games_latest) AS total_jogos,

    (SELECT COUNT(DISTINCT game_id)
     FROM rawg_gold.games_latest) AS jogos_unicos,

    (SELECT COUNT(*)
     FROM rawg_gold.games_latest
     WHERE game_id IS NULL
        OR name IS NULL
        OR TRIM(name) = '') AS jogos_invalidos,

    (SELECT COUNT(*)
     FROM (
         SELECT game_id, genre_id
         FROM rawg_gold.game_genres_latest
         GROUP BY game_id, genre_id
         HAVING COUNT(*) > 1
     )) AS generos_duplicados,

    (SELECT COUNT(*)
     FROM rawg_gold.games_latest
     WHERE rating < 0 OR rating > 5
        OR added < 0
        OR status_dropped < 0) AS metricas_invalidas
