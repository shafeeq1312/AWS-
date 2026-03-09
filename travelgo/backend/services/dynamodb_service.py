import boto3
from botocore.exceptions import ClientError


def get_dynamodb_resource(config):
    """Build a DynamoDB resource from app config."""
    access_key = config.get("AWS_ACCESS_KEY_ID")
    secret_key = config.get("AWS_SECRET_ACCESS_KEY")
    endpoint_url = config.get("DYNAMODB_ENDPOINT_URL")

    # Local dev fallback: run against DynamoDB Local without requiring AWS creds.
    if not access_key or not secret_key:
        access_key = "localdev"
        secret_key = "localdev"
        if not endpoint_url:
            endpoint_url = "http://[::1]:8000"

    kwargs = {
        "region_name": config["AWS_REGION"],
        "aws_access_key_id": access_key,
        "aws_secret_access_key": secret_key,
    }

    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url

    return boto3.resource("dynamodb", **kwargs)


def _table_exists(dynamodb_client, table_name):
    try:
        dynamodb_client.describe_table(TableName=table_name)
        return True
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code == "ResourceNotFoundException":
            return False
        raise


def ensure_tables(dynamodb_resource, table_names):
    """Create required tables if they do not already exist."""
    client = dynamodb_resource.meta.client

    for table_name in table_names:
        if _table_exists(client, table_name):
            continue

        dynamodb_resource.create_table(
            TableName=table_name,
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )

    waiter = client.get_waiter("table_exists")
    for table_name in table_names:
        waiter.wait(TableName=table_name)