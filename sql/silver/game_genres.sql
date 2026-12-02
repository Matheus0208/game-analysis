CREATE EXTERNAL TABLE `game_genres`(
  `game_id` bigint,
  `genre_id` bigint,
  `genre_name` string,
  `genre_slug` string)
PARTITIONED BY (
  `dt` string)
ROW FORMAT SERDE
  'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT
  'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT
  'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION
  's3://amzn-s3-games/silver/rawg/game_genres'
TBLPROPERTIES (
  'transient_lastDdlTime'='1795539341');
