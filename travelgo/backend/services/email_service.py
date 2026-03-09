"""
Email Service Module
Handles sending emails for booking confirmations and cancellations using Flask-Mail.
"""

import os
from flask_mail import Mail, Message


class EmailService:
    """Service for sending booking-related emails with PDF attachments."""
    
    def __init__(self, app=None):
        self.mail = None
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize the email service with Flask app."""
        self.app = app
        self.mail = Mail(app)
    
    def send_booking_confirmation(self, user_email, user_name, booking_data, invoice_path=None):
        """
        Send booking confirmation email with invoice attachment.
        
        Args:
            user_email: Recipient's email address
            user_name: Recipient's name
            booking_data: Dictionary containing booking information
            invoice_path: Path to the invoice PDF file
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self.mail:
            print(f"[EMAIL SERVICE] Mail not configured. Would send to {user_email}")
            return False
        
        try:
            booking_id = booking_data.get('booking_id', 'N/A')
            booking_type = booking_data.get('type', 'Travel').capitalize()
            total_price = booking_data.get('total_price', 0)
            additional_info = booking_data.get('additional_info', {})
            
            # Build route/location info
            if booking_type.lower() == 'hotel':
                route_info = f"Hotel: {additional_info.get('hotel_name', 'N/A')} in {additional_info.get('city', 'N/A')}"
            else:
                route_info = f"{additional_info.get('source', 'N/A')} → {additional_info.get('destination', 'N/A')}"
            
            subject = f"TravelGo Booking Confirmation - {booking_id}"
            
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #3498db, #2980b9); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                    .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                    .booking-details {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                    .detail-row {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; }}
                    .detail-label {{ font-weight: bold; color: #555; }}
                    .total {{ font-size: 1.2em; color: #27ae60; font-weight: bold; }}
                    .footer {{ text-align: center; margin-top: 30px; color: #888; font-size: 12px; }}
                    .btn {{ display: inline-block; background: #3498db; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; margin-top: 20px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>✈️ TravelGo</h1>
                        <h2>Booking Confirmed!</h2>
                    </div>
                    <div class="content">
                        <p>Dear <strong>{user_name}</strong>,</p>
                        <p>Thank you for booking with TravelGo! Your booking has been confirmed successfully.</p>
                        
                        <div class="booking-details">
                            <h3>Booking Details</h3>
                            <div class="detail-row">
                                <span class="detail-label">Booking ID:</span>
                                <span>{booking_id}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Type:</span>
                                <span>{booking_type}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Route/Location:</span>
                                <span>{route_info}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Passengers/Rooms:</span>
                                <span>{booking_data.get('passengers', 1)}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Total Amount:</span>
                                <span class="total">₹{total_price:,.2f}</span>
                            </div>
                        </div>
                        
                        <p>Please find your invoice attached to this email.</p>
                        <p>Have a great journey!</p>
                        
                        <div class="footer">
                            <p>If you have any questions, please contact us at support@travelgo.com</p>
                            <p>© 2026 TravelGo - MARTBRIDGE Organization. All rights reserved.</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg = Message(
                subject=subject,
                sender=self.app.config.get('MAIL_DEFAULT_SENDER', self.app.config.get('MAIL_USERNAME')),
                recipients=[user_email]
            )
            msg.html = html_body
            
            # Attach invoice PDF if available
            if invoice_path and os.path.exists(invoice_path):
                with open(invoice_path, 'rb') as f:
                    msg.attach(
                        filename=os.path.basename(invoice_path),
                        content_type='application/pdf',
                        data=f.read()
                    )
            
            self.mail.send(msg)
            print(f"[EMAIL SERVICE] Booking confirmation sent to {user_email}")
            return True
            
        except Exception as e:
            print(f"[EMAIL SERVICE] Failed to send email: {str(e)}")
            return False
    
    def send_cancellation_confirmation(self, user_email, user_name, booking_data):
        """
        Send booking cancellation confirmation email.
        
        Args:
            user_email: Recipient's email address
            user_name: Recipient's name
            booking_data: Dictionary containing booking information
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self.mail:
            print(f"[EMAIL SERVICE] Mail not configured. Would send cancellation to {user_email}")
            return False
        
        try:
            booking_id = booking_data.get('booking_id', 'N/A')
            booking_type = booking_data.get('type', 'Travel').capitalize()
            total_price = booking_data.get('total_price', 0)
            refund_status = booking_data.get('refund_status', 'initiated').capitalize()
            
            subject = f"TravelGo Booking Cancellation - {booking_id}"
            
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #e74c3c, #c0392b); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                    .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                    .booking-details {{ background: white; padding: 20px; border-radius: 8px; margin: 20px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                    .detail-row {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; }}
                    .detail-label {{ font-weight: bold; color: #555; }}
                    .refund {{ font-size: 1.1em; color: #f39c12; font-weight: bold; }}
                    .footer {{ text-align: center; margin-top: 30px; color: #888; font-size: 12px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>✈️ TravelGo</h1>
                        <h2>Booking Cancelled</h2>
                    </div>
                    <div class="content">
                        <p>Dear <strong>{user_name}</strong>,</p>
                        <p>Your booking has been cancelled as per your request.</p>
                        
                        <div class="booking-details">
                            <h3>Cancellation Details</h3>
                            <div class="detail-row">
                                <span class="detail-label">Booking ID:</span>
                                <span>{booking_id}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Type:</span>
                                <span>{booking_type}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Amount Paid:</span>
                                <span>₹{total_price:,.2f}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Refund Status:</span>
                                <span class="refund">{refund_status}</span>
                            </div>
                        </div>
                        
                        <p>Your refund has been initiated and will be processed within 5-7 business days.</p>
                        <p>We hope to serve you again in the future!</p>
                        
                        <div class="footer">
                            <p>If you have any questions, please contact us at support@travelgo.com</p>
                            <p>© 2026 TravelGo - MARTBRIDGE Organization. All rights reserved.</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg = Message(
                subject=subject,
                sender=self.app.config.get('MAIL_DEFAULT_SENDER', self.app.config.get('MAIL_USERNAME')),
                recipients=[user_email]
            )
            msg.html = html_body
            
            self.mail.send(msg)
            print(f"[EMAIL SERVICE] Cancellation confirmation sent to {user_email}")
            return True
            
        except Exception as e:
            print(f"[EMAIL SERVICE] Failed to send cancellation email: {str(e)}")
            return False
    
    def send_welcome_email(self, user_email, user_name):
        """
        Send welcome email to new users.
        
        Args:
            user_email: Recipient's email address
            user_name: Recipient's name
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self.mail:
            print(f"[EMAIL SERVICE] Mail not configured. Would send welcome email to {user_email}")
            return False
        
        try:
            subject = "Welcome to TravelGo! 🎉"
            
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background: linear-gradient(135deg, #27ae60, #2ecc71); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                    .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                    .features {{ margin: 20px 0; }}
                    .feature {{ padding: 10px 0; }}
                    .footer {{ text-align: center; margin-top: 30px; color: #888; font-size: 12px; }}
                    .btn {{ display: inline-block; background: #3498db; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; margin-top: 20px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>✈️ Welcome to TravelGo!</h1>
                    </div>
                    <div class="content">
                        <p>Dear <strong>{user_name}</strong>,</p>
                        <p>Welcome aboard! We're thrilled to have you as part of the TravelGo family.</p>
                        
                        <div class="features">
                            <h3>What you can do with TravelGo:</h3>
                            <div class="feature">✈️ Book Flights - Domestic & International</div>
                            <div class="feature">🏨 Reserve Hotels - Budget to Luxury</div>
                            <div class="feature">🚂 Book Train Tickets - Comfortable Rail Travel</div>
                            <div class="feature">🚌 Reserve Bus Seats - Intercity & Long Distance</div>
                            <div class="feature">📊 Compare Prices - Find the Best Deals</div>
                        </div>
                        
                        <p>Start exploring and book your next adventure today!</p>
                        
                        <div class="footer">
                            <p>Happy Travels! 🌍</p>
                            <p>© 2026 TravelGo - MARTBRIDGE Organization. All rights reserved.</p>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg = Message(
                subject=subject,
                sender=self.app.config.get('MAIL_DEFAULT_SENDER', self.app.config.get('MAIL_USERNAME')),
                recipients=[user_email]
            )
            msg.html = html_body
            
            self.mail.send(msg)
            print(f"[EMAIL SERVICE] Welcome email sent to {user_email}")
            return True
            
        except Exception as e:
            print(f"[EMAIL SERVICE] Failed to send welcome email: {str(e)}")
            return False
