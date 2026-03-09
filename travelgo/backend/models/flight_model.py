from datetime import datetime
from decimal import Decimal
import uuid

from botocore.exceptions import ClientError

from models.dynamodb_base import DynamoBaseModel


class FlightModel(DynamoBaseModel):
    """Flight model backed by DynamoDB."""

    def __init__(self, dynamodb_resource, table_name):
        super().__init__(dynamodb_resource, table_name)

    def create_flight(self, provider_name, source, destination, departure_date, departure_time,
                      arrival_time, price, total_seats=100, available_seats=None):
        flight_id = str(uuid.uuid4())
        flight = {
            "id": flight_id,
            "provider_name": provider_name,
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
        self._put_item(flight)
        return flight_id

    def find_by_id(self, flight_id):
        return self._get_item(flight_id)

    def search_flights(self, source=None, destination=None, departure_date=None,
                       min_price=None, max_price=None, sort_by="price", only_available=True):
        flights = self._scan_all()

        if source:
            flights = [f for f in flights if f.get("source", "").lower() == source.lower()]
        if destination:
            flights = [f for f in flights if f.get("destination", "").lower() == destination.lower()]
        if departure_date:
            flights = [f for f in flights if f.get("departure_date") == departure_date]
        if min_price is not None:
            flights = [f for f in flights if f.get("price", 0) >= min_price]
        if max_price is not None:
            flights = [f for f in flights if f.get("price", 0) <= max_price]
        if only_available:
            flights = [f for f in flights if f.get("available_seats", 0) > 0]

        reverse = sort_by != "price"
        flights.sort(key=lambda x: x.get(sort_by, 0), reverse=reverse)
        return flights

    def get_all_flights(self, only_available=True):
        flights = self._scan_all()
        if only_available:
            flights = [f for f in flights if f.get("available_seats", 0) > 0]
        return flights

    def update_flight(self, flight_id, data):
        flight = self.find_by_id(flight_id)
        if not flight:
            return False
        flight.update(data)
        self._put_item(flight)
        return True

    def delete_flight(self, flight_id):
        self._delete_item(flight_id)
        return True

    def decrease_seats(self, flight_id, count=1):
        try:
            self.table.update_item(
                Key={"id": flight_id},
                UpdateExpression="SET available_seats = available_seats - :count",
                ConditionExpression="available_seats >= :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise

    def increase_seats(self, flight_id, count=1):
        try:
            self.table.update_item(
                Key={"id": flight_id},
                UpdateExpression="SET available_seats = available_seats + :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError:
            return False

    def check_availability(self, flight_id, required_seats=1):
        flight = self.find_by_id(flight_id)
        if flight:
            return flight.get("available_seats", 0) >= required_seats
        return False
