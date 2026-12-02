CREATE EXTERNAL TABLE `game_developers`(
  `game_id` bigint,
  `developer_id` bigint,
  `developer_name` string,
  `developer_slug` string,
  `detail_ingested_at` timestamp)
ROW FORMAT SERDE
  'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT
  'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT
  'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION
  's3://amzn-s3-games/silver/rawg/game_developers'
TBLPROPERTIES (
  'classification'='parquet',
  'transient_lastDdlTime'='1796056273');
