resource "aws_cloudwatch_event_rule" "pipeline_failure" {
  name           = "rawg-pipeline-failure-alert"
  description    = "Alerta de falhas do pipeline RAWG"
  event_bus_name = "default"
  state          = "ENABLED"

  event_pattern = jsonencode({
    source        = ["aws.states"]
    "detail-type" = ["Step Functions Execution Status Change"]

    detail = {
      stateMachineArn = [
        "arn:aws:states:us-east-1:640721113748:stateMachine:rawg-bronze-silver-pipeline"
      ]
      status = ["FAILED", "TIMED_OUT", "ABORTED"]
    }
  })
}

resource "aws_cloudwatch_event_target" "failure_email" {
  rule           = aws_cloudwatch_event_rule.pipeline_failure.name
  event_bus_name = "default"
  target_id      = "rawg-failure-email"
  arn            = "arn:aws:sns:us-east-1:640721113748:rawg-pipeline-alertas"

  input_transformer {
    input_paths = {
      execution = "$.detail.executionArn"
      status    = "$.detail.status"
      when      = "$.time"
    }

    input_template = replace(replace(jsonencode("ALERTA - PIPELINE RAWG\nStatus: <status>\nExecucao: <execution>\nHorario UTC: <when>"), "\\u003c", "<"), "\\u003e", ">")
  }
}

resource "aws_sns_topic" "pipeline_alerts" {
  name = "rawg-pipeline-alertas"

  policy = jsonencode({
    Version = "2008-10-17"
    Id      = "__default_policy_ID"

    Statement = [
      {
        Sid    = "__default_statement_ID"
        Effect = "Allow"

        Principal = {
          AWS = "*"
        }

        Action = [
          "SNS:GetTopicAttributes",
          "SNS:SetTopicAttributes",
          "SNS:AddPermission",
          "SNS:RemovePermission",
          "SNS:DeleteTopic",
          "SNS:Subscribe",
          "SNS:ListSubscriptionsByTopic",
          "SNS:Publish"
        ]

        Resource = "arn:aws:sns:us-east-1:640721113748:rawg-pipeline-alertas"

        Condition = {
          StringEquals = {
            "AWS:SourceOwner" = "640721113748"
          }
        }
      },
      {
        Sid    = "AllowRAWGEventBridgeAlerts"
        Effect = "Allow"

        Principal = {
          Service = "events.amazonaws.com"
        }

        Action   = "sns:Publish"
        Resource = "arn:aws:sns:us-east-1:640721113748:rawg-pipeline-alertas"
      }
    ]
  })

  lifecycle {
    prevent_destroy = true
  }
}
