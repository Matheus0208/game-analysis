CREATE VIEW rawg_gold.monetization_comparison AS
SELECT
  m.monetization_type
, COUNT(*) total_jogos
, ROUND(AVG((CASE WHEN (g.ratings_count > 0) THEN g.rating END)), 2) media_rating
, ROUND(AVG((CASE WHEN (g.metacritic > 0) THEN g.metacritic END)), 2) media_metacritic
, SUM(COALESCE(g.added, 0)) total_adicoes
, ROUND(AVG(CAST(g.added AS DOUBLE)), 2) media_adicoes_por_jogo
, SUM(COALESCE(g.status_dropped, 0)) total_abandonos
, ROUND(((1E2 * SUM(COALESCE(g.status_dropped, 0))) / NULLIF(SUM(COALESCE(g.added, 0)), 0)), 2) percentual_abandono
FROM
  (rawg_gold.games_latest g
INNER JOIN rawg_gold.game_monetization m ON (g.game_id = m.game_id))
WHERE (m.monetization_type IN ('pago', 'gratuito', 'misto'))
GROUP BY m.monetization_type;
