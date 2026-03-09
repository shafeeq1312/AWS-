from datetime import datetime
from decimal import Decimal


def utc_now_iso():
    """Return a sortable UTC timestamp string."""
    return datetime.utcnow().isoformat() + "Z"


def serialize_value(value):
    """Convert Python values to DynamoDB-compatible values."""
    if isinstance(value, datetime):
        return value.isoformat() + "Z"
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize_value(v) for v in value]
    return value


def deserialize_value(value):
    """Convert DynamoDB-decoded values back to plain Python values."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: deserialize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [deserialize_value(v) for v in value]
    return value


class DynamoBaseModel:
    """Shared DynamoDB model helpers."""

    def __init__(self, dynamodb_resource, table_name):
        self.table = dynamodb_resource.Table(table_name)

    def _serialize_item(self, item):
        return {k: serialize_value(v) for k, v in item.items()}

    def _normalize_item(self, item):
        if not item:
            return None
        normalized = deserialize_value(item)
        if "id" in normalized:
            normalized["_id"] = normalized["id"]
        return normalized

    def _get_item(self, item_id):
        result = self.table.get_item(Key={"id": item_id})
        return self._normalize_item(result.get("Item"))

    def _put_item(self, item):
        writable = dict(item)
        if writable.get("_id") == writable.get("id"):
            writable.pop("_id", None)
        self.table.put_item(Item=self._serialize_item(writable))

    def _delete_item(self, item_id):
        self.table.delete_item(Key={"id": item_id})

    def _scan_all(self):
        items = []
        response = self.table.scan()
        items.extend(response.get("Items", []))
        while "LastEvaluatedKey" in response:
            response = self.table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
            items.extend(response.get("Items", []))
        return [self._normalize_item(item) for item in items]