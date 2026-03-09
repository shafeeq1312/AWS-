from datetime import datetime
from decimal import Decimal
import uuid

from botocore.exceptions import ClientError

from models.dynamodb_base import DynamoBaseModel


class TrainModel(DynamoBaseModel):
    """Train model backed by DynamoDB."""

    def __init__(self, dynamodb_resource, table_name):
        super().__init__(dynamodb_resource, table_name)

    def create_train(self, provider_name, train_number, source, destination, departure_date,
                     departure_time, arrival_time, price, total_seats=200, available_seats=None):
        train_id = str(uuid.uuid4())
        train = {
            "id": train_id,
            "provider_name": provider_name,
            "train_number": train_number,
            "source": source,
            "destination": destination,
            "departure_date": departure_date,
            "departure_time": departure_time,
            "arrival_time": arrival_time,
            "price": int(price),
            "total_seats": int(total_seats),
            "available_seats": int(available_seats if available_seats is not None else total_seats),
            "created_at": datetime.utcnow().isoformat() + "Z",
        }
        self._put_item(train)
        return train_id

    def find_by_id(self, train_id):
        return self._get_item(train_id)

    def search_trains(self, source=None, destination=None, departure_date=None,
                      min_price=None, max_price=None, sort_by="price", only_available=True):
        trains = self._scan_all()

        if source:
            trains = [t for t in trains if t.get("source", "").lower() == source.lower()]
        if destination:
            trains = [t for t in trains if t.get("destination", "").lower() == destination.lower()]
        if departure_date:
            trains = [t for t in trains if t.get("departure_date") == departure_date]
        if min_price is not None:
            trains = [t for t in trains if t.get("price", 0) >= min_price]
        if max_price is not None:
            trains = [t for t in trains if t.get("price", 0) <= max_price]
        if only_available:
            trains = [t for t in trains if t.get("available_seats", 0) > 0]

        reverse = sort_by != "price"
        trains.sort(key=lambda x: x.get(sort_by, 0), reverse=reverse)
        return trains

    def get_all_trains(self, only_available=True):
        trains = self._scan_all()
        if only_available:
            trains = [t for t in trains if t.get("available_seats", 0) > 0]
        return trains

    def update_train(self, train_id, data):
        train = self.find_by_id(train_id)
        if not train:
            return False
        train.update(data)
        self._put_item(train)
        return True

    def delete_train(self, train_id):
        self._delete_item(train_id)
        return True

    def decrease_seats(self, train_id, count=1):
        try:
            self.table.update_item(
                Key={"id": train_id},
                UpdateExpression="SET available_seats = available_seats - :count",
                ConditionExpression="available_seats >= :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise

    def increase_seats(self, train_id, count=1):
        try:
            self.table.update_item(
                Key={"id": train_id},
                UpdateExpression="SET available_seats = available_seats + :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError:
            return False

    def check_availability(self, train_id, required_seats=1):
        train = self.find_by_id(train_id)
        if train:
            return train.get("available_seats", 0) >= required_seats
        return False
