"""
Invoice Service Module
Generates PDF invoices for bookings using ReportLab.
"""

import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT


class InvoiceService:
    """Service for generating PDF invoices for bookings."""
    
    def __init__(self, app_config):
        self.config = app_config
        # Create invoices directory if it doesn't exist
        self.invoices_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'invoices')
        if not os.path.exists(self.invoices_dir):
            os.makedirs(self.invoices_dir)
    
    def generate_invoice(self, booking_data, user_data):
        """
        Generate a PDF invoice for a booking.
        
        Args:
            booking_data: Dictionary containing booking information
            user_data: Dictionary containing user information
        
        Returns:
            str: Path to the generated invoice PDF
        """
        booking_id = booking_data.get('booking_id', 'UNKNOWN')
        filename = f"invoice_{booking_id}.pdf"
        filepath = os.path.join(self.invoices_dir, filename)
        
        # Create the PDF document
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # Build the invoice content
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#2c3e50')
        )
        
        header_style = ParagraphStyle(
            'HeaderStyle',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.HexColor('#3498db')
        )
        
        normal_style = ParagraphStyle(
            'NormalStyle',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=6
        )
        
        # Company Header
        story.append(Paragraph("✈️ TravelGo", title_style))
        story.append(Paragraph("Your Journey, Our Priority", ParagraphStyle(
            'Tagline', parent=styles['Normal'], fontSize=12, 
            alignment=TA_CENTER, textColor=colors.grey
        )))
        story.append(Spacer(1, 30))
        
        # Invoice Header
        story.append(Paragraph("BOOKING INVOICE", ParagraphStyle(
            'InvoiceTitle', parent=styles['Heading1'], fontSize=18, 
            alignment=TA_CENTER, textColor=colors.HexColor('#27ae60')
        )))
        story.append(Spacer(1, 20))
        
        # Invoice Details Table
        invoice_date = datetime.utcnow().strftime('%B %d, %Y')
        booking_date = booking_data.get('booking_date', datetime.utcnow())
        if isinstance(booking_date, datetime):
            booking_date = booking_date.strftime('%B %d, %Y')
        
        invoice_info = [
            ['Invoice Number:', booking_id],
            ['Invoice Date:', invoice_date],
            ['Booking Date:', booking_date],
        ]
        
        invoice_table = Table(invoice_info, colWidths=[2.5*inch, 3*inch])
        invoice_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(invoice_table)
        story.append(Spacer(1, 25))
        
        # Customer Details Section
        story.append(Paragraph("Customer Details", header_style))
        customer_info = [
            ['Name:', user_data.get('name', 'N/A')],
            ['Email:', user_data.get('email', 'N/A')],
        ]
        
        customer_table = Table(customer_info, colWidths=[2.5*inch, 3*inch])
        customer_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(customer_table)
        story.append(Spacer(1, 25))
        
        # Booking Details Section
        story.append(Paragraph("Booking Details", header_style))
        
        booking_type = booking_data.get('type', 'N/A').capitalize()
        additional_info = booking_data.get('additional_info', {})
        
        # Build booking details based on type
        booking_details = [
            ['Travel Type:', booking_type],
            ['Booking Status:', booking_data.get('status', 'N/A').capitalize()],
        ]
        
        if booking_type.lower() == 'flight':
            booking_details.extend([
                ['Airline:', additional_info.get('airline', additional_info.get('provider_name', 'N/A'))],
                ['Route:', f"{additional_info.get('source', 'N/A')} → {additional_info.get('destination', 'N/A')}"],
                ['Departure:', additional_info.get('departure_time', 'N/A')],
                ['Date:', additional_info.get('departure_date', 'N/A')],
            ])
        elif booking_type.lower() == 'hotel':
            booking_details.extend([
                ['Hotel:', additional_info.get('hotel_name', 'N/A')],
                ['City:', additional_info.get('city', 'N/A')],
                ['Check-in:', additional_info.get('check_in', additional_info.get('check_in_date', 'N/A'))],
                ['Check-out:', additional_info.get('check_out', additional_info.get('check_out_date', 'N/A'))],
            ])
        elif booking_type.lower() == 'train':
            booking_details.extend([
                ['Train:', f"{additional_info.get('train_name', additional_info.get('provider_name', 'N/A'))} ({additional_info.get('train_number', '')})"],
                ['Route:', f"{additional_info.get('source', 'N/A')} → {additional_info.get('destination', 'N/A')}"],
                ['Departure:', additional_info.get('departure_time', 'N/A')],
                ['Date:', additional_info.get('departure_date', 'N/A')],
            ])
        elif booking_type.lower() == 'bus':
            booking_details.extend([
                ['Operator:', additional_info.get('operator', additional_info.get('provider_name', 'N/A'))],
                ['Bus Type:', additional_info.get('bus_type', 'N/A')],
                ['Route:', f"{additional_info.get('source', 'N/A')} → {additional_info.get('destination', 'N/A')}"],
                ['Departure:', additional_info.get('departure_time', 'N/A')],
                ['Date:', additional_info.get('departure_date', 'N/A')],
            ])
        
        booking_details.append(['Passengers/Rooms:', str(booking_data.get('passengers', 1))])
        
        details_table = Table(booking_details, colWidths=[2.5*inch, 3*inch])
        details_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ecf0f1')),
        ]))
        story.append(details_table)
        story.append(Spacer(1, 30))
        
        # Payment Summary Section
        story.append(Paragraph("Payment Summary", header_style))
        
        total_price = booking_data.get('total_price', 0)
        passengers = booking_data.get('passengers', 1)
        unit_price = total_price / passengers if passengers > 0 else total_price
        
        payment_data = [
            ['Description', 'Qty', 'Unit Price', 'Amount'],
            [f'{booking_type} Booking', str(passengers), f'₹{unit_price:,.2f}', f'₹{total_price:,.2f}'],
            ['', '', 'Subtotal:', f'₹{total_price:,.2f}'],
            ['', '', 'Tax (0%):', '₹0.00'],
            ['', '', 'Total:', f'₹{total_price:,.2f}'],
        ]
        
        payment_table = Table(payment_data, colWidths=[2.5*inch, 0.8*inch, 1.2*inch, 1.2*inch])
        payment_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, 1), 1, colors.HexColor('#bdc3c7')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('FONTNAME', (2, -3), (2, -1), 'Helvetica-Bold'),
            ('FONTNAME', (-1, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (-1, -1), (-1, -1), 12),
            ('TEXTCOLOR', (-1, -1), (-1, -1), colors.HexColor('#27ae60')),
        ]))
        story.append(payment_table)
        story.append(Spacer(1, 40))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer', parent=styles['Normal'], fontSize=9, 
            alignment=TA_CENTER, textColor=colors.grey
        )
        story.append(Paragraph("Thank you for booking with TravelGo!", footer_style))
        story.append(Paragraph("For support, contact: support@travelgo.com | +91-1234567890", footer_style))
        story.append(Spacer(1, 10))
        story.append(Paragraph(f"This is a computer-generated invoice. Generated on {invoice_date}", footer_style))
        
        # Build the PDF
        doc.build(story)
        
        return filepath
    
    def get_invoice_path(self, booking_id):
        """Get the path to an existing invoice."""
        filename = f"invoice_{booking_id}.pdf"
        filepath = os.path.join(self.invoices_dir, filename)
        if os.path.exists(filepath):
            return filepath
        return None
    
    def invoice_exists(self, booking_id):
        """Check if an invoice exists for a booking."""
        return self.get_invoice_path(booking_id) is not None
