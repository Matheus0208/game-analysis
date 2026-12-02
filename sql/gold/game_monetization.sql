CREATE EXTERNAL TABLE `game_monetization`(
  `game_id` string COMMENT 'from deserializer',
  `monetization_type` string COMMENT 'from deserializer',
  `platform_reference` string COMMENT 'from deserializer',
  `source_url` string COMMENT 'from deserializer',
  `verified_at` string COMMENT 'from deserializer')
ROW FORMAT SERDE
  'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
  'quoteChar'='\"',
  'separatorChar'=',')
STORED AS INPUTFORMAT
  'org.apache.hadoop.mapred.TextInputFormat'
OUTPUTFORMAT
  'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION
  's3://amzn-s3-games/gold/rawg/monetization_reference'
TBLPROPERTIES (
  'classification'='csv',
  'skip.header.line.count'='1',
  'transient_lastDdlTime'='1796142244');
