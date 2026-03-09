from datetime import datetime
from collections import defaultdict
import random
import string
import uuid

from models.dynamodb_base import DynamoBaseModel


class BookingModel(DynamoBaseModel):
    """Booking model backed by DynamoDB with cancellation support."""

    def __init__(self, dynamodb_resource, table_name):
        super().__init__(dynamodb_resource, table_name)

    def generate_booking_id(self):
        prefix = "TG"
        random_part = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return f"{prefix}{random_part}"

    def _generate_unique_booking_id(self):
        for _ in range(10):
            booking_id = self.generate_booking_id()
            if not self.find_by_booking_id(booking_id):
                return booking_id
        return f"TG{uuid.uuid4().hex[:8].upper()}"

    def create_booking(self, user_id, booking_type, reference_id, passengers=1,
                       total_price=0, additional_info=None, payment_info=None):
        booking = {
            "id": str(uuid.uuid4()),
            "booking_id": self._generate_unique_booking_id(),
            "user_id": str(user_id),
            "type": booking_type,
            "reference_id": str(reference_id),
            "passengers": int(passengers),
            "total_price": float(total_price),
            "status": "confirmed",
            "cancellation_date": None,
            "refund_status": None,
            "additional_info": additional_info or {},
            "payment_info": payment_info or {},
            "booking_date": datetime.utcnow().isoformat() + "Z",
            "invoice_path": None,
        }
        self._put_item(booking)
        booking["_id"] = booking["id"]
        return booking

    def find_by_id(self, booking_id):
        return self._get_item(booking_id)

    def find_by_booking_id(self, booking_id):
        for booking in self._scan_all():
            if booking.get("booking_id") == booking_id:
                return booking
        return None

    def get_user_bookings(self, user_id):
        bookings = [b for b in self._scan_all() if b.get("user_id") == str(user_id)]
        return sorted(bookings, key=lambda x: x.get("booking_date", ""), reverse=True)

    def get_user_bookings_by_type(self, user_id, booking_type):
        bookings = [
            b for b in self._scan_all()
            if b.get("user_id") == str(user_id) and b.get("type") == booking_type
        ]
        return sorted(bookings, key=lambda x: x.get("booking_date", ""), reverse=True)

    def _update_booking(self, booking_id, updates):
        booking = self.find_by_id(booking_id)
        if not booking:
            return False
        booking.update(updates)
        self._put_item(booking)
        return True

    def update_status(self, booking_id, status):
        return self._update_booking(booking_id, {"status": status})

    def cancel_booking(self, booking_id):
        return self._update_booking(booking_id, {
            "status": "cancelled",
            "cancellation_date": datetime.utcnow().isoformat() + "Z",
            "refund_status": "initiated",
        })

    def update_refund_status(self, booking_id, refund_status):
        return self._update_booking(booking_id, {"refund_status": refund_status})

    def set_invoice_path(self, booking_id, invoice_path):
        return self._update_booking(booking_id, {"invoice_path": invoice_path})

    def get_all_bookings(self):
        return sorted(self._scan_all(), key=lambda x: x.get("booking_date", ""), reverse=True)

    def get_booking_stats(self, user_id=None):
        bookings = self._scan_all()
        if user_id:
            bookings = [b for b in bookings if b.get("user_id") == str(user_id)]

        grouped = defaultdict(lambda: {"count": 0, "total_spent": 0.0})
        for booking in bookings:
            key = booking.get("type", "unknown")
            grouped[key]["count"] += 1
            grouped[key]["total_spent"] += float(booking.get("total_price", 0) or 0)

        return [
            {"_id": booking_type, "count": values["count"], "total_spent": values["total_spent"]}
            for booking_type, values in grouped.items()
        ]

    def get_confirmed_booking(self, booking_id, user_id):
        for booking in self._scan_all():
            if (
                booking.get("booking_id") == booking_id
                and booking.get("user_id") == str(user_id)
                and booking.get("status") == "confirmed"
            ):
                return booking
        return None

    def get_booked_seats(self, reference_id, booking_type):
        booked_seats = set()
        for booking in self._scan_all():
            if (
                booking.get("reference_id") == str(reference_id)
                and booking.get("type") == booking_type
                and booking.get("status") == "confirmed"
            ):
                seat_numbers = (booking.get("additional_info") or {}).get("seat_numbers", [])
                if isinstance(seat_numbers, list):
                    booked_seats.update(seat_numbers)
        return booked_seats
