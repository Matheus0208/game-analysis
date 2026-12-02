CREATE EXTERNAL TABLE `games`(
  `game_id` bigint,
  `name` string,
  `slug` string,
  `release_date` date,
  `release_year` int,
  `rating` double,
  `rating_top` bigint,
  `ratings_count` bigint,
  `reviews_count` bigint,
  `metacritic` bigint,
  `added` bigint,
  `playtime` bigint,
  `status_beaten` bigint,
  `status_dropped` bigint,
  `status_owned` bigint,
  `status_playing` bigint,
  `status_toplay` bigint,
  `status_yet` bigint,
  `ratings_exceptional` bigint,
  `ratings_recommended` bigint,
  `ratings_meh` bigint,
  `ratings_skip` bigint,
  `is_free_to_play` boolean,
  `updated_at` timestamp,
  `ingested_at` timestamp)
PARTITIONED BY (
  `dt` string)
ROW FORMAT SERDE
  'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT
  'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT
  'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION
  's3://amzn-s3-games/silver/rawg/games'
TBLPROPERTIES (
  'transient_lastDdlTime'='1795539317');
