from datetime import datetime
from decimal import Decimal
import uuid

from botocore.exceptions import ClientError

from models.dynamodb_base import DynamoBaseModel


class BusModel(DynamoBaseModel):
    """Bus model backed by DynamoDB."""

    def __init__(self, dynamodb_resource, table_name):
        super().__init__(dynamodb_resource, table_name)

    def create_bus(self, provider_name, bus_type, source, destination, departure_date,
                   departure_time, arrival_time, price, total_seats=40, available_seats=None):
        bus_id = str(uuid.uuid4())
        bus = {
            "id": bus_id,
            "provider_name": provider_name,
            "bus_type": bus_type,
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
        self._put_item(bus)
        return bus_id

    def find_by_id(self, bus_id):
        return self._get_item(bus_id)

    def search_buses(self, source=None, destination=None, departure_date=None, bus_type=None,
                     min_price=None, max_price=None, sort_by="price", only_available=True):
        buses = self._scan_all()

        if source:
            buses = [b for b in buses if b.get("source", "").lower() == source.lower()]
        if destination:
            buses = [b for b in buses if b.get("destination", "").lower() == destination.lower()]
        if departure_date:
            buses = [b for b in buses if b.get("departure_date") == departure_date]
        if bus_type:
            term = bus_type.lower()
            buses = [b for b in buses if term in b.get("bus_type", "").lower()]
        if min_price is not None:
            buses = [b for b in buses if b.get("price", 0) >= min_price]
        if max_price is not None:
            buses = [b for b in buses if b.get("price", 0) <= max_price]
        if only_available:
            buses = [b for b in buses if b.get("available_seats", 0) > 0]

        reverse = sort_by != "price"
        buses.sort(key=lambda x: x.get(sort_by, 0), reverse=reverse)
        return buses

    def get_all_buses(self, only_available=True):
        buses = self._scan_all()
        if only_available:
            buses = [b for b in buses if b.get("available_seats", 0) > 0]
        return buses

    def update_bus(self, bus_id, data):
        bus = self.find_by_id(bus_id)
        if not bus:
            return False
        bus.update(data)
        self._put_item(bus)
        return True

    def delete_bus(self, bus_id):
        self._delete_item(bus_id)
        return True

    def decrease_seats(self, bus_id, count=1):
        try:
            self.table.update_item(
                Key={"id": bus_id},
                UpdateExpression="SET available_seats = available_seats - :count",
                ConditionExpression="available_seats >= :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise

    def increase_seats(self, bus_id, count=1):
        try:
            self.table.update_item(
                Key={"id": bus_id},
                UpdateExpression="SET available_seats = available_seats + :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError:
            return False

    def check_availability(self, bus_id, required_seats=1):
        bus = self.find_by_id(bus_id)
        if bus:
            return bus.get("available_seats", 0) >= required_seats
        return False
