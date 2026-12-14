resource "aws_glue_job" "silver_prod" {
  name         = "rawg-silver-prod"
  role_arn     = "arn:aws:iam::640721113748:role/role-glue-transformation"
  glue_version = "5.0"

  worker_type       = "G.1X"
  number_of_workers = 2
  max_retries       = 0
  timeout           = 480
  execution_class   = "STANDARD"

  command {
    name            = "glueetl"
    script_location = "s3://aws-glue-assets-640721113748-us-east-1/scripts/rawg-silver-prod.py"
    python_version  = "3"
  }

  execution_property {
    max_concurrent_runs = 1
  }

  default_arguments = {
    "--enable-metrics"               = ""
    "--enable-spark-ui"              = "true"
    "--spark-event-logs-path"        = "s3://aws-glue-assets-640721113748-us-east-1/sparkHistoryLogs/"
    "--enable-job-insights"          = "true"
    "--enable-observability-metrics" = "true"
    "--conf"                         = "spark.eventLog.rolling.enabled=true --conf spark.sql.catalog.glue_catalog.glue.skip-name-validation=true"
    "--enable-glue-datacatalog"      = ""
    "--input"                        = "s3://amzn-s3-games/bronze/rawg/game_list/dt=2026-10-30/"
    "--job-bookmark-option"          = "job-bookmark-disable"
    "--job-language"                 = "python"
    "--TempDir"                      = "s3://aws-glue-assets-640721113748-us-east-1/temporary/"
    "--output"                       = "s3://amzn-s3-games/silver/rawg/"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_glue_job" "developers_prod" {
  name         = "rawg-developers-prod"
  role_arn     = "arn:aws:iam::640721113748:role/role-glue-transformation"
  glue_version = "5.0"

  worker_type       = "G.1X"
  number_of_workers = 2
  max_retries       = 0
  timeout           = 480
  execution_class   = "STANDARD"

  command {
    name            = "glueetl"
    script_location = "s3://aws-glue-assets-640721113748-us-east-1/scripts/rawg-developers-prod.py"
    python_version  = "3"
  }

  execution_property {
    max_concurrent_runs = 1
  }

  default_arguments = {
    "--enable-metrics"               = ""
    "--enable-spark-ui"              = "true"
    "--spark-event-logs-path"        = "s3://aws-glue-assets-640721113748-us-east-1/sparkHistoryLogs/"
    "--enable-job-insights"          = "true"
    "--enable-observability-metrics" = "true"
    "--conf"                         = "spark.eventLog.rolling.enabled=true --conf spark.sql.catalog.glue_catalog.glue.skip-name-validation=true"
    "--enable-glue-datacatalog"      = ""
    "--input"                        = "s3://amzn-s3-games/bronze/rawg/details/"
    "--job-bookmark-option"          = "job-bookmark-disable"
    "--job-language"                 = "python"
    "--TempDir"                      = "s3://aws-glue-assets-640721113748-us-east-1/temporary/"
    "--output"                       = "s3://amzn-s3-games/silver/rawg/game_developers/"
  }

  lifecycle {
    prevent_destroy = true
  }
}
