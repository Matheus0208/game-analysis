import {
  to = aws_cloudwatch_event_rule.pipeline_failure
  id = "rawg-pipeline-failure-alert"
}

import {
  to = aws_cloudwatch_event_target.failure_email
  id = "default/rawg-pipeline-failure-alert/rawg-failure-email"
}

import {
  to = aws_sns_topic.pipeline_alerts
  id = "arn:aws:sns:us-east-1:640721113748:rawg-pipeline-alertas"
}

import {
  to = aws_glue_job.silver_prod
  id = "rawg-silver-prod"
}

import {
  to = aws_glue_job.developers_prod
  id = "rawg-developers-prod"
}
