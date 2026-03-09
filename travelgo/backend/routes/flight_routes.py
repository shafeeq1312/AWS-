"""
Flight Routes Module
Handles flight search, details, and booking with real-time availability.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from routes.auth_routes import login_required

flight_bp = Blueprint('flights', __name__)

# Global references to be set during initialization
_flight_model = None
_booking_model = None
_user_model = None
_invoice_service = None
_email_service = None


def init_flight_routes(flight_model, booking_model, notification_service=None, 
                       user_model=None, invoice_service=None, email_service=None):
    """Initialize flight routes with dependencies."""
    global _flight_model, _booking_model, _user_model, _invoice_service, _email_service
    
    _flight_model = flight_model
    _booking_model = booking_model
    _user_model = user_model
    _invoice_service = invoice_service
    _email_service = email_service
    
    @flight_bp.route('/flights')
    def flights():
        """Search and list available flights with filters."""
        source = request.args.get('source', '').strip()
        destination = request.args.get('destination', '').strip()
        departure_date = request.args.get('date', '').strip()
        min_price = request.args.get('min_price', type=int)
        max_price = request.args.get('max_price', type=int)
        sort_by = request.args.get('sort_by', 'price')
        
        # Input validation
        if source:
            source = source[:100]  # Limit input length
        if destination:
            destination = destination[:100]
        
        flights_list = _flight_model.search_flights(
            source=source if source else None,
            destination=destination if destination else None,
            departure_date=departure_date if departure_date else None,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            only_available=True  # Only show available flights
        )
        
        # Convert ObjectId to string for template
        for flight in flights_list:
            flight['_id'] = str(flight['_id'])
        
        return render_template('flights.html', 
                             flights=flights_list,
                             source=source,
                             destination=destination,
                             date=departure_date,
                             min_price=min_price,
                             max_price=max_price,
                             sort_by=sort_by)
    
    @flight_bp.route('/flights/<flight_id>')
    def flight_details(flight_id):
        """Redirect to flight booking page."""
        # Input validation
        if not flight_id or len(flight_id) > 50:
            flash('Invalid flight ID.', 'error')
            return redirect(url_for('flights.flights'))
        
        flight = _flight_model.find_by_id(flight_id)
        if not flight:
            flash('Flight not found.', 'error')
            return redirect(url_for('flights.flights'))
        
        # Redirect to booking page
        return redirect(url_for('flights.book_flight', flight_id=flight_id))
    
    @flight_bp.route('/flights/book/<flight_id>', methods=['GET', 'POST'])
    @login_required
    def book_flight(flight_id):
        """Book a flight with overbooking prevention."""
        # Input validation
        if not flight_id or len(flight_id) > 50:
            flash('Invalid flight ID.', 'error')
            return redirect(url_for('flights.flights'))
        
        flight = _flight_model.find_by_id(flight_id)
        
        if not flight:
            flash('Flight not found.', 'error')
            return redirect(url_for('flights.flights'))
        
        if request.method == 'POST':
            # Validate passenger count
            try:
                passengers = int(request.form.get('passengers', 1))
                if passengers < 1 or passengers > 10:
                    raise ValueError("Invalid passenger count")
            except (ValueError, TypeError):
                flash('Invalid number of passengers.', 'error')
                return redirect(url_for('flights.flight_details', flight_id=flight_id))
            
            # Check availability before booking (prevent overbooking)
            if not _flight_model.check_availability(flight_id, passengers):
                flash('Not enough seats available. Please try with fewer passengers.', 'error')
                return redirect(url_for('flights.flight_details', flight_id=flight_id))
            
            # Redirect to payment page
            return redirect(url_for('bookings.payment_page',
                                   booking_type='flight',
                                   item_id=flight_id,
                                   passengers=passengers))
        
        flight['_id'] = str(flight['_id'])
        return render_template('book_flight.html', flight=flight)
    
    return flight_bp
