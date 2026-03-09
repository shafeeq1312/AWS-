from datetime import datetime

class NotificationService:
    """Service for handling notifications (email simulation via console)."""
    
    def __init__(self, config=None):
        self.config = config
        self.notifications = []
    
    def _log_notification(self, notification_type, recipient, subject, body):
        """Log notification to console and store in memory."""
        notification = {
            'type': notification_type,
            'recipient': recipient,
            'subject': subject,
            'body': body,
            'timestamp': datetime.utcnow()
        }
        self.notifications.append(notification)
        
        print("\n" + "=" * 60)
        print(f"📧 NOTIFICATION ({notification_type.upper()})")
        print("=" * 60)
        print(f"To: {recipient}")
        print(f"Subject: {subject}")
        print("-" * 60)
        print(body)
        print("=" * 60 + "\n")
        
        return notification
    
    def send_welcome_email(self, email, name):
        """Send welcome email to new user."""
        subject = "Welcome to TravelGo! 🎉"
        body = f"""
Dear {name},

Welcome to TravelGo - Your unified travel booking platform!

With TravelGo, you can:
✈️ Search and book flights
🏨 Find and reserve hotels
🚆 Book train tickets
🚌 Reserve bus seats
📊 Compare prices across options
📋 Manage all your bookings in one place

Start exploring now and make your travel planning seamless!

Happy Travels,
The TravelGo Team
MARTBRIDGE Organization
        """
        return self._log_notification('email', email, subject, body)
    
    def send_booking_confirmation(self, email, name, booking):
        """Send booking confirmation email."""
        booking_type = booking['type'].capitalize()
        subject = f"Booking Confirmed - {booking['booking_id']} ✅"
        
        additional_info = booking.get('additional_info', {})
        details = "\n".join([f"  • {k.replace('_', ' ').title()}: {v}" 
                           for k, v in additional_info.items()])
        
        body = f"""
Dear {name},

Your {booking_type} booking has been confirmed! 🎉

Booking Details:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Booking ID: {booking['booking_id']}
Type: {booking_type}
Status: {booking['status'].upper()}
Passengers/Rooms: {booking['passengers']}
Total Amount: ₹{booking['total_price']:,.2f}

{booking_type} Information:
{details}

Booking Date: {booking['booking_date'].strftime('%B %d, %Y at %I:%M %p')}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Thank you for choosing TravelGo!
You can view and manage your booking in your dashboard.

Happy Travels,
The TravelGo Team
        """
        return self._log_notification('email', email, subject, body)
    
    def send_cancellation_notification(self, email, name, booking_id):
        """Send booking cancellation notification."""
        subject = f"Booking Cancelled - {booking_id}"
        body = f"""
Dear {name},

Your booking with ID {booking_id} has been cancelled.

If you did not request this cancellation, please contact our support team immediately.

Regards,
The TravelGo Team
        """
        return self._log_notification('email', email, subject, body)
    
    def send_reminder(self, email, name, booking, hours_before=24):
        """Send upcoming travel reminder."""
        booking_type = booking['type'].capitalize()
        subject = f"Reminder: Your {booking_type} is coming up! ⏰"
        body = f"""
Dear {name},

This is a friendly reminder that your {booking_type} is scheduled in {hours_before} hours.

Booking ID: {booking['booking_id']}

Please ensure you have all necessary documents ready.

Have a great trip!
The TravelGo Team
        """
        return self._log_notification('email', email, subject, body)
    
    def get_user_notifications(self, email, limit=10):
        """Get recent notifications for a user."""
        user_notifications = [n for n in self.notifications if n['recipient'] == email]
        return sorted(user_notifications, key=lambda x: x['timestamp'], reverse=True)[:limit]
