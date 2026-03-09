"""
Bus Routes Module
Handles bus search, details, and booking with real-time availability.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from routes.auth_routes import login_required

bus_bp = Blueprint('buses', __name__)

# Global references
_bus_model = None
_booking_model = None
_user_model = None
_invoice_service = None
_email_service = None


def init_bus_routes(bus_model, booking_model, notification_service=None,
                    user_model=None, invoice_service=None, email_service=None):
    """Initialize bus routes with dependencies."""
    global _bus_model, _booking_model, _user_model, _invoice_service, _email_service
    
    _bus_model = bus_model
    _booking_model = booking_model
    _user_model = user_model
    _invoice_service = invoice_service
    _email_service = email_service
    
    @bus_bp.route('/buses')
    def buses():
        """Search and list available buses with filters."""
        source = request.args.get('source', '').strip()
        destination = request.args.get('destination', '').strip()
        departure_date = request.args.get('date', '').strip()
        bus_type = request.args.get('bus_type', '').strip()
        min_price = request.args.get('min_price', type=int)
        max_price = request.args.get('max_price', type=int)
        sort_by = request.args.get('sort_by', 'price')
        
        if source:
            source = source[:100]
        if destination:
            destination = destination[:100]
        
        buses_list = _bus_model.search_buses(
            source=source if source else None,
            destination=destination if destination else None,
            departure_date=departure_date if departure_date else None,
            bus_type=bus_type if bus_type else None,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            only_available=True
        )
        
        for bus in buses_list:
            bus['_id'] = str(bus['_id'])
        
        return render_template('buses.html', 
                             buses=buses_list,
                             source=source,
                             destination=destination,
                             date=departure_date,
                             bus_type=bus_type,
                             min_price=min_price,
                             max_price=max_price,
                             sort_by=sort_by)
    
    @bus_bp.route('/buses/<bus_id>')
    def bus_details(bus_id):
        """Redirect to bus booking page."""
        if not bus_id or len(bus_id) > 50:
            flash('Invalid bus ID.', 'error')
            return redirect(url_for('buses.buses'))
        
        bus = _bus_model.find_by_id(bus_id)
        if not bus:
            flash('Bus not found.', 'error')
            return redirect(url_for('buses.buses'))
        
        # Redirect to booking page
        return redirect(url_for('buses.book_bus', bus_id=bus_id))
    
    @bus_bp.route('/buses/book/<bus_id>', methods=['GET', 'POST'])
    @login_required
    def book_bus(bus_id):
        """Book a bus with overbooking prevention."""
        if not bus_id or len(bus_id) > 50:
            flash('Invalid bus ID.', 'error')
            return redirect(url_for('buses.buses'))
        
        bus = _bus_model.find_by_id(bus_id)
        
        if not bus:
            flash('Bus not found.', 'error')
            return redirect(url_for('buses.buses'))
        
        if request.method == 'POST':
            try:
                passengers = int(request.form.get('passengers', 1))
                if passengers < 1 or passengers > 10:
                    raise ValueError("Invalid passenger count")
            except (ValueError, TypeError):
                flash('Invalid number of passengers.', 'error')
                return redirect(url_for('buses.bus_details', bus_id=bus_id))
            
            if not _bus_model.check_availability(bus_id, passengers):
                flash('Not enough seats available.', 'error')
                return redirect(url_for('buses.bus_details', bus_id=bus_id))
            
            # Redirect to payment page
            return redirect(url_for('bookings.payment_page',
                                   booking_type='bus',
                                   item_id=bus_id,
                                   passengers=passengers))
        
        bus['_id'] = str(bus['_id'])
        return render_template('book_bus.html', bus=bus)
    
    return bus_bp
