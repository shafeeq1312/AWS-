"""
Train Routes Module
Handles train search, details, and booking with real-time availability.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from routes.auth_routes import login_required

train_bp = Blueprint('trains', __name__)

# Global references
_train_model = None
_booking_model = None
_user_model = None
_invoice_service = None
_email_service = None


def init_train_routes(train_model, booking_model, notification_service=None,
                      user_model=None, invoice_service=None, email_service=None):
    """Initialize train routes with dependencies."""
    global _train_model, _booking_model, _user_model, _invoice_service, _email_service
    
    _train_model = train_model
    _booking_model = booking_model
    _user_model = user_model
    _invoice_service = invoice_service
    _email_service = email_service
    
    @train_bp.route('/trains')
    def trains():
        """Search and list available trains with filters."""
        source = request.args.get('source', '').strip()
        destination = request.args.get('destination', '').strip()
        departure_date = request.args.get('date', '').strip()
        min_price = request.args.get('min_price', type=int)
        max_price = request.args.get('max_price', type=int)
        sort_by = request.args.get('sort_by', 'price')
        
        # Input validation
        if source:
            source = source[:100]
        if destination:
            destination = destination[:100]
        
        trains_list = _train_model.search_trains(
            source=source if source else None,
            destination=destination if destination else None,
            departure_date=departure_date if departure_date else None,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            only_available=True
        )
        
        for train in trains_list:
            train['_id'] = str(train['_id'])
        
        return render_template('trains.html', 
                             trains=trains_list,
                             source=source,
                             destination=destination,
                             date=departure_date,
                             min_price=min_price,
                             max_price=max_price,
                             sort_by=sort_by)
    
    @train_bp.route('/trains/<train_id>')
    def train_details(train_id):
        """Redirect to train booking page."""
        if not train_id or len(train_id) > 50:
            flash('Invalid train ID.', 'error')
            return redirect(url_for('trains.trains'))
        
        train = _train_model.find_by_id(train_id)
        if not train:
            flash('Train not found.', 'error')
            return redirect(url_for('trains.trains'))
        
        # Redirect to booking page
        return redirect(url_for('trains.book_train', train_id=train_id))
    
    @train_bp.route('/trains/book/<train_id>', methods=['GET', 'POST'])
    @login_required
    def book_train(train_id):
        """Book a train with overbooking prevention."""
        if not train_id or len(train_id) > 50:
            flash('Invalid train ID.', 'error')
            return redirect(url_for('trains.trains'))
        
        train = _train_model.find_by_id(train_id)
        
        if not train:
            flash('Train not found.', 'error')
            return redirect(url_for('trains.trains'))
        
        if request.method == 'POST':
            try:
                passengers = int(request.form.get('passengers', 1))
                if passengers < 1 or passengers > 10:
                    raise ValueError("Invalid passenger count")
            except (ValueError, TypeError):
                flash('Invalid number of passengers.', 'error')
                return redirect(url_for('trains.train_details', train_id=train_id))
            
            # Check availability
            if not _train_model.check_availability(train_id, passengers):
                flash('Not enough seats available.', 'error')
                return redirect(url_for('trains.train_details', train_id=train_id))
            
            # Redirect to payment page
            return redirect(url_for('bookings.payment_page',
                                   booking_type='train',
                                   item_id=train_id,
                                   passengers=passengers))
        
        train['_id'] = str(train['_id'])
        return render_template('book_train.html', train=train)
    
    return train_bp
