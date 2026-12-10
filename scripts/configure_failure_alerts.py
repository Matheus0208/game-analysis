
import json

import boto3


REGION = "us-east-1"
ACCOUNT = "640721113748"

STATE_MACHINE = (
    f"arn:aws:states:{REGION}:{ACCOUNT}:"
    "stateMachine:rawg-bronze-silver-pipeline"
)

TOPIC = (
    f"arn:aws:sns:{REGION}:{ACCOUNT}:rawg-pipeline-alertas"
)

RULE_NAME = "rawg-pipeline-failure-alert"


def main():
    session = boto3.Session(region_name=REGION)

    sts = session.client("sts")
    if sts.get_caller_identity()["Account"] != ACCOUNT:
        raise RuntimeError("Conta AWS diferente da esperada.")

    sfn = session.client("stepfunctions")
    sfn.describe_state_machine(stateMachineArn=STATE_MACHINE)

    sns = session.client("sns")
    attrs = sns.get_topic_attributes(TopicArn=TOPIC)["Attributes"]

    if int(attrs["SubscriptionsConfirmed"]) < 1:
        raise RuntimeError("Nao ha assinatura SNS confirmada.")

    events = session.client("events")

    pattern = {
        "source": ["aws.states"],
        "detail-type": [
            "Step Functions Execution Status Change"
        ],
        "detail": {
            "stateMachineArn": [STATE_MACHINE],
            "status": ["FAILED", "TIMED_OUT", "ABORTED"],
        },
    }

    rule = events.put_rule(
        Name=RULE_NAME,
        Description="Alerta de falhas do pipeline RAWG",
        EventPattern=json.dumps(pattern),
        State="ENABLED",
        EventBusName="default",
    )

    rule_arn = rule["RuleArn"]

    policy = json.loads(attrs["Policy"])
    statements = policy["Statement"]

    if isinstance(statements, dict):
        statements = [statements]
        policy["Statement"] = statements

    sid = "AllowRAWGEventBridgeAlerts"

    if not any(s.get("Sid") == sid for s in statements):
        statements.append({
            "Sid": sid,
            "Effect": "Allow",
            "Principal": {
                "Service": "events.amazonaws.com"
            },
            "Action": "sns:Publish",
            "Resource": TOPIC,
        })

        sns.set_topic_attributes(
            TopicArn=TOPIC,
            AttributeName="Policy",
            AttributeValue=json.dumps(policy),
        )

    template = json.dumps(
        "ALERTA - PIPELINE RAWG\n"
        "Status: <status>\n"
        "Execucao: <execution>\n"
        "Horario UTC: <when>"
    )

    result = events.put_targets(
        Rule=RULE_NAME,
        EventBusName="default",
        Targets=[{
            "Id": "rawg-failure-email",
            "Arn": TOPIC,
            "InputTransformer": {
                "InputPathsMap": {
                    "status": "$.detail.status",
                    "execution": "$.detail.executionArn",
                    "when": "$.time",
                },
                "InputTemplate": template,
            },
        }],
    )

    if result["FailedEntryCount"] != 0:
        raise RuntimeError(
            f"Falha ao configurar destino: {result['FailedEntries']}"
        )

    print("\nMONITORAMENTO RAWG CONFIGURADO")
    print(f"Regra: {RULE_NAME}")
    print(f"ARN: {rule_arn}")
    print("Destino: Amazon SNS")
    print("Estados: FAILED, TIMED_OUT, ABORTED")
    print("Status: ENABLED")


if __name__ == "__main__":
    main()
