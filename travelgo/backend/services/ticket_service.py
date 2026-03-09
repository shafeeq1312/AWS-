"""
QR Ticket Service
Generates QR code-based tickets for bookings with verification support.
"""

import qrcode
from io import BytesIO
import base64
import json
import hashlib
from datetime import datetime
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph
import os


class TicketService:
    """Service for generating QR code tickets and verification."""
    
    def __init__(self, tickets_folder='tickets'):
        # Use absolute path relative to this file's directory
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.tickets_folder = os.path.join(base_dir, tickets_folder)
        if not os.path.exists(self.tickets_folder):
            os.makedirs(self.tickets_folder)
        # Secret key for verification hash
        self.secret_key = os.environ.get('TICKET_SECRET', 'TravelGo2024SecretKey')
    
    def generate_verification_hash(self, booking_id, user_id):
        """Generate a verification hash for the booking."""
        data = f"{booking_id}:{user_id}:{self.secret_key}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def verify_ticket(self, booking_id, user_id, verification_hash):
        """Verify if a ticket is authentic."""
        expected_hash = self.generate_verification_hash(booking_id, user_id)
        return verification_hash == expected_hash
    
    def generate_qr_code(self, booking_data, base_url=None, size=10):
        """Generate QR code image for booking."""
        booking_id = booking_data.get('booking_id')
        
        # Create verification hash
        verify_hash = self.generate_verification_hash(
            booking_id,
            str(booking_data.get('user_id'))
        )
        
        # Use full URL if base_url is provided, otherwise relative
        if base_url:
            verify_url = f"{base_url}/bookings/verify-ticket/{booking_id}?hash={verify_hash}"
        else:
            verify_url = f"/bookings/verify-ticket/{booking_id}?hash={verify_hash}"
        
        # Generate QR code with direct URL (scannable)
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=size,
            border=2,
        )
        qr.add_data(verify_url)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="#1e293b", back_color="white")
        
        # Convert to bytes
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        return buffer
    
    def get_qr_base64(self, booking_data, base_url=None):
        """Get QR code as base64 string for embedding in HTML."""
        qr_buffer = self.generate_qr_code(booking_data, base_url=base_url, size=8)
        qr_base64 = base64.b64encode(qr_buffer.getvalue()).decode()
        return f"data:image/png;base64,{qr_base64}"
    
    def generate_ticket_pdf(self, booking, user_data, base_url=None):
        """Generate a PDF ticket with QR code."""
        booking_id = booking.get('booking_id')
        filename = f"ticket_{booking_id}.pdf"
        filepath = os.path.join(self.tickets_folder, filename)
        self._base_url = base_url  # Store for QR generation
        
        # Page size - A5 landscape for ticket feel
        width, height = A5[1], A5[0]  # Landscape
        
        c = canvas.Canvas(filepath, pagesize=(width, height))
        
        # Background gradient effect (simplified)
        c.setFillColor(colors.HexColor('#1e293b'))
        c.rect(0, 0, width, height, fill=1)
        
        # Header strip
        c.setFillColor(colors.HexColor('#6366f1'))
        c.rect(0, height - 50, width, 50, fill=1)
        
        # TravelGo Logo/Title
        c.setFillColor(colors.white)
        c.setFont('Helvetica-Bold', 24)
        c.drawString(20, height - 35, "TravelGo")
        
        # Ticket type badge
        booking_type = booking.get('type', 'booking').upper()
        c.setFont('Helvetica-Bold', 12)
        c.drawRightString(width - 20, height - 35, f"E-TICKET • {booking_type}")
        
        # Main content area
        c.setFillColor(colors.white)
        c.roundRect(15, 55, width - 30, height - 120, 10, fill=1)
        
        # Booking ID prominently
        c.setFillColor(colors.HexColor('#1e293b'))
        c.setFont('Helvetica-Bold', 16)
        c.drawString(30, height - 85, f"Booking ID: {booking_id}")
        
        # Status badge
        status = booking.get('status', 'confirmed').upper()
        if status == 'CONFIRMED':
            c.setFillColor(colors.HexColor('#22c55e'))
        else:
            c.setFillColor(colors.HexColor('#ef4444'))
        c.roundRect(width - 120, height - 95, 90, 25, 5, fill=1)
        c.setFillColor(colors.white)
        c.setFont('Helvetica-Bold', 10)
        c.drawCentredString(width - 75, height - 87, status)
        
        # Divider line
        c.setStrokeColor(colors.HexColor('#e2e8f0'))
        c.setLineWidth(1)
        c.line(30, height - 105, width - 30, height - 105)
        
        # Passenger/Guest info
        c.setFillColor(colors.HexColor('#64748b'))
        c.setFont('Helvetica', 9)
        c.drawString(30, height - 125, "PASSENGER/GUEST")
        c.setFillColor(colors.HexColor('#1e293b'))
        c.setFont('Helvetica-Bold', 14)
        c.drawString(30, height - 142, user_data.get('name', 'Guest'))
        
        # Additional info based on booking type
        additional_info = booking.get('additional_info', {})
        y_pos = height - 165
        
        c.setFillColor(colors.HexColor('#64748b'))
        c.setFont('Helvetica', 9)
        
        if booking.get('type') in ['flight', 'train', 'bus']:
            # Route info
            source = additional_info.get('source', 'N/A')
            destination = additional_info.get('destination', 'N/A')
            
            c.drawString(30, y_pos, "FROM")
            c.drawString(150, y_pos, "TO")
            
            c.setFillColor(colors.HexColor('#1e293b'))
            c.setFont('Helvetica-Bold', 12)
            c.drawString(30, y_pos - 15, source)
            c.drawString(150, y_pos - 15, destination)
            
            # Time info
            c.setFillColor(colors.HexColor('#64748b'))
            c.setFont('Helvetica', 9)
            c.drawString(30, y_pos - 40, "DEPARTURE")
            c.drawString(150, y_pos - 40, "DATE")
            
            c.setFillColor(colors.HexColor('#1e293b'))
            c.setFont('Helvetica-Bold', 11)
            c.drawString(30, y_pos - 55, additional_info.get('departure_time', 'N/A'))
            c.drawString(150, y_pos - 55, additional_info.get('departure_date', 'N/A'))
            
            # Seat numbers if available
            seat_numbers = additional_info.get('seat_numbers', [])
            if seat_numbers:
                c.setFillColor(colors.HexColor('#64748b'))
                c.setFont('Helvetica', 9)
                c.drawString(30, y_pos - 80, "SEAT(S)")
                c.setFillColor(colors.HexColor('#6366f1'))
                c.setFont('Helvetica-Bold', 14)
                c.drawString(30, y_pos - 97, ', '.join(seat_numbers))
        
        elif booking.get('type') == 'hotel':
            # Hotel info
            c.drawString(30, y_pos, "HOTEL")
            c.setFillColor(colors.HexColor('#1e293b'))
            c.setFont('Helvetica-Bold', 12)
            c.drawString(30, y_pos - 15, additional_info.get('hotel_name', 'N/A'))
            
            c.setFillColor(colors.HexColor('#64748b'))
            c.setFont('Helvetica', 9)
            c.drawString(30, y_pos - 40, "CHECK-IN")
            c.drawString(150, y_pos - 40, "CHECK-OUT")
            
            c.setFillColor(colors.HexColor('#1e293b'))
            c.setFont('Helvetica-Bold', 11)
            c.drawString(30, y_pos - 55, additional_info.get('check_in', 'N/A'))
            c.drawString(150, y_pos - 55, additional_info.get('check_out', 'N/A'))
        
        # Passengers/Rooms count
        c.setFillColor(colors.HexColor('#64748b'))
        c.setFont('Helvetica', 9)
        label = "ROOMS" if booking.get('type') == 'hotel' else "PASSENGERS"
        c.drawString(250, height - 125, label)
        c.setFillColor(colors.HexColor('#1e293b'))
        c.setFont('Helvetica-Bold', 20)
        c.drawString(250, height - 150, str(booking.get('passengers', 1)))
        
        # Generate and add QR code
        qr_buffer = self.generate_qr_code(booking, base_url=getattr(self, '_base_url', None), size=6)
        from reportlab.lib.utils import ImageReader
        qr_img = ImageReader(qr_buffer)
        qr_size = 80
        qr_x = width - qr_size - 30
        qr_y = 70
        
        # QR code background
        c.setFillColor(colors.white)
        c.roundRect(qr_x - 10, qr_y - 10, qr_size + 20, qr_size + 35, 5, fill=1)
        
        c.drawImage(qr_img, qr_x, qr_y, width=qr_size, height=qr_size)
        
        c.setFillColor(colors.HexColor('#64748b'))
        c.setFont('Helvetica', 7)
        c.drawCentredString(qr_x + qr_size/2, qr_y - 5, "Scan to verify")
        
        # Total price
        c.setFillColor(colors.HexColor('#1e293b'))
        c.setFont('Helvetica', 9)
        c.drawString(30, 85, "TOTAL PAID")
        c.setFont('Helvetica-Bold', 18)
        total = booking.get('total_price', 0)
        c.drawString(30, 65, f"₹{total:,.0f}")
        
        # Footer
        c.setFillColor(colors.HexColor('#94a3b8'))
        c.setFont('Helvetica', 7)
        c.drawCentredString(width/2, 25, f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')} • TravelGo E-Ticket")
        c.drawCentredString(width/2, 15, "This is an electronically generated ticket. Keep it safe for travel.")
        
        # Decorative elements
        c.setStrokeColor(colors.HexColor('#6366f1'))
        c.setLineWidth(3)
        c.line(0, 52, width, 52)
        
        c.save()
        return filepath
    
    def get_ticket_path(self, booking_id):
        """Get the path to a generated ticket."""
        filename = f"ticket_{booking_id}.pdf"
        filepath = os.path.join(self.tickets_folder, filename)
        if os.path.exists(filepath):
            return filepath
        return None
