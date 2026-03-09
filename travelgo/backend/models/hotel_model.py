from datetime import datetime
from decimal import Decimal
import uuid

from botocore.exceptions import ClientError

from models.dynamodb_base import DynamoBaseModel


class HotelModel(DynamoBaseModel):
    """Hotel model backed by DynamoDB."""

    def __init__(self, dynamodb_resource, table_name):
        super().__init__(dynamodb_resource, table_name)

    def create_hotel(self, hotel_name, city, address, check_in_date, check_out_date,
                     price_per_night, rating, total_rooms=50, available_rooms=None, amenities=None):
        hotel_id = str(uuid.uuid4())
        hotel = {
            "id": hotel_id,
            "hotel_name": hotel_name,
            "city": city,
            "address": address,
            "check_in_date": check_in_date,
            "check_out_date": check_out_date,
            "price_per_night": int(price_per_night),
            "rating": float(rating),
            "total_rooms": int(total_rooms),
            "available_rooms": int(available_rooms if available_rooms is not None else total_rooms),
            "amenities": amenities or [],
            "created_at": datetime.utcnow().isoformat() + "Z",
        }
        self._put_item(hotel)
        return hotel_id

    def find_by_id(self, hotel_id):
        return self._get_item(hotel_id)

    def search_hotels(self, city=None, check_in_date=None, check_out_date=None,
                      min_price=None, max_price=None, min_rating=None,
                      sort_by="price_per_night", only_available=True):
        hotels = self._scan_all()

        if city:
            hotels = [h for h in hotels if h.get("city", "").lower() == city.lower()]
        if check_in_date:
            hotels = [h for h in hotels if h.get("check_in_date") == check_in_date]
        if check_out_date:
            hotels = [h for h in hotels if h.get("check_out_date") == check_out_date]
        if min_price is not None:
            hotels = [h for h in hotels if h.get("price_per_night", 0) >= min_price]
        if max_price is not None:
            hotels = [h for h in hotels if h.get("price_per_night", 0) <= max_price]
        if min_rating is not None:
            hotels = [h for h in hotels if h.get("rating", 0) >= min_rating]
        if only_available:
            hotels = [h for h in hotels if h.get("available_rooms", 0) > 0]

        reverse = sort_by != "price_per_night"
        hotels.sort(key=lambda x: x.get(sort_by, 0), reverse=reverse)
        return hotels

    def get_all_hotels(self, only_available=True):
        hotels = self._scan_all()
        if only_available:
            hotels = [h for h in hotels if h.get("available_rooms", 0) > 0]
        return hotels

    def update_hotel(self, hotel_id, data):
        hotel = self.find_by_id(hotel_id)
        if not hotel:
            return False
        hotel.update(data)
        self._put_item(hotel)
        return True

    def delete_hotel(self, hotel_id):
        self._delete_item(hotel_id)
        return True

    def decrease_rooms(self, hotel_id, count=1):
        try:
            self.table.update_item(
                Key={"id": hotel_id},
                UpdateExpression="SET available_rooms = available_rooms - :count",
                ConditionExpression="available_rooms >= :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise

    def increase_rooms(self, hotel_id, count=1):
        try:
            self.table.update_item(
                Key={"id": hotel_id},
                UpdateExpression="SET available_rooms = available_rooms + :count",
                ExpressionAttributeValues={":count": Decimal(str(count))},
            )
            return True
        except ClientError:
            return False

    def check_availability(self, hotel_id, required_rooms=1):
        hotel = self.find_by_id(hotel_id)
        if hotel:
            return hotel.get("available_rooms", 0) >= required_rooms
        return False
