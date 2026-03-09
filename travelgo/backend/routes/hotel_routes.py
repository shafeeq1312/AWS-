"""
Hotel Routes Module
Handles hotel search, details, and booking with real-time availability.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from routes.auth_routes import login_required

hotel_bp = Blueprint('hotels', __name__)

# Global references
_hotel_model = None
_booking_model = None
_user_model = None
_invoice_service = None
_email_service = None


def init_hotel_routes(hotel_model, booking_model, notification_service=None,
                      user_model=None, invoice_service=None, email_service=None):
    """Initialize hotel routes with dependencies."""
    global _hotel_model, _booking_model, _user_model, _invoice_service, _email_service
    
    _hotel_model = hotel_model
    _booking_model = booking_model
    _user_model = user_model
    _invoice_service = invoice_service
    _email_service = email_service
    
    @hotel_bp.route('/hotels')
    def hotels():
        """Search and list available hotels with filters."""
        city = request.args.get('city', '').strip()
        check_in_date = request.args.get('date', '').strip()
        min_price = request.args.get('min_price', type=int)
        max_price = request.args.get('max_price', type=int)
        min_rating = request.args.get('min_rating', type=float)
        sort_by = request.args.get('sort_by', 'price_per_night')
        
        if city:
            city = city[:100]
        
        hotels_list = _hotel_model.search_hotels(
            city=city if city else None,
            check_in_date=check_in_date if check_in_date else None,
            min_price=min_price,
            max_price=max_price,
            min_rating=min_rating,
            sort_by=sort_by,
            only_available=True
        )
        
        for hotel in hotels_list:
            hotel['_id'] = str(hotel['_id'])
        
        return render_template('hotels.html', 
                             hotels=hotels_list,
                             city=city,
                             date=check_in_date,
                             min_price=min_price,
                             max_price=max_price,
                             min_rating=min_rating,
                             sort_by=sort_by)
    
    @hotel_bp.route('/hotels/<hotel_id>')
    def hotel_details(hotel_id):
        """Redirect to hotel booking page."""
        if not hotel_id or len(hotel_id) > 50:
            flash('Invalid hotel ID.', 'error')
            return redirect(url_for('hotels.hotels'))
        
        hotel = _hotel_model.find_by_id(hotel_id)
        if not hotel:
            flash('Hotel not found.', 'error')
            return redirect(url_for('hotels.hotels'))
        
        # Redirect to booking page
        return redirect(url_for('hotels.book_hotel', hotel_id=hotel_id))
    
    @hotel_bp.route('/hotels/book/<hotel_id>', methods=['GET', 'POST'])
    @login_required
    def book_hotel(hotel_id):
        """Book a hotel with overbooking prevention."""
        if not hotel_id or len(hotel_id) > 50:
            flash('Invalid hotel ID.', 'error')
            return redirect(url_for('hotels.hotels'))
        
        hotel = _hotel_model.find_by_id(hotel_id)
        
        if not hotel:
            flash('Hotel not found.', 'error')
            return redirect(url_for('hotels.hotels'))
        
        if request.method == 'POST':
            try:
                rooms = int(request.form.get('rooms', 1))
                nights = int(request.form.get('nights', 1))
                if rooms < 1 or rooms > 10 or nights < 1 or nights > 30:
                    raise ValueError("Invalid values")
            except (ValueError, TypeError):
                flash('Invalid number of rooms or nights.', 'error')
                return redirect(url_for('hotels.hotel_details', hotel_id=hotel_id))
            
            check_in = request.form.get('check_in', '')
            check_out = request.form.get('check_out', '')
            
            if not _hotel_model.check_availability(hotel_id, rooms):
                flash('Not enough rooms available.', 'error')
                return redirect(url_for('hotels.hotel_details', hotel_id=hotel_id))
            
            # Redirect to payment page
            return redirect(url_for('bookings.payment_page',
                                   booking_type='hotel',
                                   item_id=hotel_id,
                                   passengers=rooms,
                                   nights=nights,
                                   check_in=check_in,
                                   check_out=check_out))
        
        hotel['_id'] = str(hotel['_id'])
        return render_template('book_hotel.html', hotel=hotel)
    
    return hotel_bp
