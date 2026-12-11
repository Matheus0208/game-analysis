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
