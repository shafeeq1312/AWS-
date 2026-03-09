"""
Booking Routes Module
Handles booking history, details, cancellation, seat selection, QR tickets, and invoice downloads.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file, jsonify
from routes.auth_routes import login_required
import json

booking_bp = Blueprint('bookings', __name__)

# Global references to be set during initialization
_booking_model = None
_flight_model = None
_hotel_model = None
_train_model = None
_bus_model = None
_user_model = None
_invoice_service = None
_email_service = None
_ticket_service = None


def init_booking_routes(booking_model, flight_model, hotel_model, train_model, bus_model,
                        user_model=None, invoice_service=None, email_service=None, ticket_service=None):
    """Initialize booking routes with dependencies."""
    global _booking_model, _flight_model, _hotel_model, _train_model, _bus_model
    global _user_model, _invoice_service, _email_service, _ticket_service
    
    _booking_model = booking_model
    _flight_model = flight_model
    _hotel_model = hotel_model
    _train_model = train_model
    _bus_model = bus_model
    _user_model = user_model
    _invoice_service = invoice_service
    _email_service = email_service
    _ticket_service = ticket_service
    
    @booking_bp.route('/bookings')
    @login_required
    def booking_history():
        """Display user's booking history with status and refund info."""
        booking_type = request.args.get('type', '')
        
        if booking_type:
            bookings = _booking_model.get_user_bookings_by_type(
                session['user_id'], 
                booking_type
            )
        else:
            bookings = _booking_model.get_user_bookings(session['user_id'])
        
        # Enrich bookings with reference details
        enriched_bookings = []
        for booking in bookings:
            booking['_id'] = str(booking['_id'])
            booking['reference_id'] = str(booking['reference_id'])
            
            # Get reference details based on type
            ref_details = None
            if booking['type'] == 'flight':
                ref_details = _flight_model.find_by_id(booking['reference_id'])
            elif booking['type'] == 'hotel':
                ref_details = _hotel_model.find_by_id(booking['reference_id'])
            elif booking['type'] == 'train':
                ref_details = _train_model.find_by_id(booking['reference_id'])
            elif booking['type'] == 'bus':
                ref_details = _bus_model.find_by_id(booking['reference_id'])
            
            if ref_details:
                ref_details['_id'] = str(ref_details['_id'])
                booking['reference_details'] = ref_details
            
            # Check if invoice exists
            if _invoice_service:
                booking['has_invoice'] = _invoice_service.invoice_exists(booking['booking_id'])
            else:
                booking['has_invoice'] = False
            
            enriched_bookings.append(booking)
        
        # Get stats
        stats = _booking_model.get_booking_stats(session['user_id'])
        
        return render_template('booking_history.html', 
                             bookings=enriched_bookings,
                             stats=stats,
                             selected_type=booking_type)
    
    @booking_bp.route('/bookings/<booking_id>')
    @login_required
    def booking_details(booking_id):
        """Display detailed booking information."""
        booking = _booking_model.find_by_booking_id(booking_id)
        
        if not booking:
            flash('Booking not found.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        # Verify user owns this booking
        if str(booking['user_id']) != session['user_id']:
            flash('Unauthorized access.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        booking['_id'] = str(booking['_id'])
        booking['reference_id'] = str(booking['reference_id'])
        
        # Get reference details
        ref_details = None
        if booking['type'] == 'flight':
            ref_details = _flight_model.find_by_id(booking['reference_id'])
        elif booking['type'] == 'hotel':
            ref_details = _hotel_model.find_by_id(booking['reference_id'])
        elif booking['type'] == 'train':
            ref_details = _train_model.find_by_id(booking['reference_id'])
        elif booking['type'] == 'bus':
            ref_details = _bus_model.find_by_id(booking['reference_id'])
        
        if ref_details:
            ref_details['_id'] = str(ref_details['_id'])
            booking['reference_details'] = ref_details
        
        # Check if invoice exists
        if _invoice_service:
            booking['has_invoice'] = _invoice_service.invoice_exists(booking['booking_id'])
        else:
            booking['has_invoice'] = False
        
        return render_template('booking_details.html', booking=booking)
    
    @booking_bp.route('/bookings/cancel/<booking_id>', methods=['POST'])
    @login_required
    def cancel_booking(booking_id):
        """
        Cancel a booking with full refund workflow.
        - Changes booking status to cancelled
        - Increases available_seats/rooms
        - Initiates refund
        - Sends cancellation email
        """
        booking = _booking_model.find_by_booking_id(booking_id)
        
        if not booking:
            flash('Booking not found.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        # Verify user owns this booking (security check)
        if str(booking['user_id']) != session['user_id']:
            flash('Unauthorized access.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        if booking['status'] == 'cancelled':
            flash('Booking is already cancelled.', 'warning')
            return redirect(url_for('bookings.booking_history'))
        
        # Get passenger/room count for seat restoration
        passengers = booking.get('passengers', 1)
        
        # Restore availability based on booking type
        reference_id = str(booking['reference_id'])
        if booking['type'] == 'flight':
            _flight_model.increase_seats(reference_id, passengers)
        elif booking['type'] == 'hotel':
            _hotel_model.increase_rooms(reference_id, passengers)
        elif booking['type'] == 'train':
            _train_model.increase_seats(reference_id, passengers)
        elif booking['type'] == 'bus':
            _bus_model.increase_seats(reference_id, passengers)
        
        # Cancel the booking (updates status, cancellation_date, refund_status)
        _booking_model.cancel_booking(str(booking['_id']))
        
        # Send cancellation email
        if _email_service:
            # Get updated booking data
            updated_booking = _booking_model.find_by_booking_id(booking_id)
            _email_service.send_cancellation_confirmation(
                session['user_email'],
                session['user_name'],
                updated_booking
            )
        
        flash(f'Booking {booking_id} has been cancelled. Refund initiated.', 'success')
        return redirect(url_for('bookings.booking_history'))
    
    @booking_bp.route('/bookings/download-invoice/<booking_id>')
    @login_required
    def download_invoice(booking_id):
        """Download or generate invoice PDF for a booking."""
        booking = _booking_model.find_by_booking_id(booking_id)
        
        if not booking:
            flash('Booking not found.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        # Verify user owns this booking
        if str(booking['user_id']) != session['user_id']:
            flash('Unauthorized access.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        if not _invoice_service:
            flash('Invoice service not available.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        # Check if invoice already exists
        invoice_path = _invoice_service.get_invoice_path(booking_id)
        
        if not invoice_path:
            # Generate new invoice
            user_data = {
                'name': session.get('user_name', 'N/A'),
                'email': session.get('user_email', 'N/A')
            }
            
            # Get full user data if available
            if _user_model:
                user = _user_model.find_by_id(session['user_id'])
                if user:
                    user_data = user
            
            invoice_path = _invoice_service.generate_invoice(booking, user_data)
            
            # Update booking with invoice path
            _booking_model.set_invoice_path(str(booking['_id']), invoice_path)
        
        return send_file(
            invoice_path,
            as_attachment=True,
            download_name=f"invoice_{booking_id}.pdf",
            mimetype='application/pdf'
        )
    
    @booking_bp.route('/select-seat/<booking_type>/<item_id>')
    @login_required
    def select_seat(booking_type, item_id):
        """
        Display seat selection page for transport bookings.
        booking_type: 'flight', 'train', or 'bus'
        item_id: The ID of the flight/train/bus
        """
        # Validate booking type
        if booking_type not in ['flight', 'train', 'bus']:
            flash('Invalid booking type for seat selection.', 'error')
            return redirect(url_for('index'))
        
        # Get item details
        item = None
        if booking_type == 'flight':
            item = _flight_model.find_by_id(item_id)
        elif booking_type == 'train':
            item = _train_model.find_by_id(item_id)
        elif booking_type == 'bus':
            item = _bus_model.find_by_id(item_id)
        
        if not item:
            flash(f'{booking_type.capitalize()} not found.', 'error')
            return redirect(url_for('index'))
        
        item['_id'] = str(item['_id'])
        
        # Get passengers from query string
        passengers = request.args.get('passengers', 1, type=int)
        if passengers < 1 or passengers > 10:
            passengers = 1
        
        # Get already booked seats for this item
        booked_seats = _booking_model.get_booked_seats(item_id, booking_type)
        
        # Generate seat layout (8 rows x 6 seats = 48 seats)
        seat_layout = generate_seat_layout(booked_seats)
        
        return render_template('select_seat.html',
                             booking_type=booking_type,
                             item=item,
                             passengers=passengers,
                             booked_seats=booked_seats,
                             seat_layout=seat_layout,
                             seat_layout_json=json.dumps(seat_layout))
    
    @booking_bp.route('/confirm-seat/<booking_type>/<item_id>', methods=['POST'])
    @login_required
    def confirm_seat(booking_type, item_id):
        """
        Confirm seat selection and create booking.
        """
        if booking_type not in ['flight', 'train', 'bus']:
            flash('Invalid booking type.', 'error')
            return redirect(url_for('index'))
        
        # Get selected seats
        selected_seats = request.form.get('selected_seats', '')
        passengers = request.form.get('passengers', 1, type=int)
        
        if not selected_seats:
            flash('Please select seat(s) before confirming.', 'error')
            return redirect(url_for('bookings.select_seat', 
                                   booking_type=booking_type, 
                                   item_id=item_id,
                                   passengers=passengers))
        
        seat_list = [s.strip() for s in selected_seats.split(',') if s.strip()]
        
        if len(seat_list) != passengers:
            flash(f'Please select exactly {passengers} seat(s).', 'error')
            return redirect(url_for('bookings.select_seat',
                                   booking_type=booking_type,
                                   item_id=item_id,
                                   passengers=passengers))
        
        # Verify seats are still available
        booked_seats = _booking_model.get_booked_seats(item_id, booking_type)
        for seat in seat_list:
            if seat in booked_seats:
                flash(f'Seat {seat} is no longer available. Please select another.', 'error')
                return redirect(url_for('bookings.select_seat',
                                       booking_type=booking_type,
                                       item_id=item_id,
                                       passengers=passengers))
        
        # Redirect to payment page with seat info
        return redirect(url_for('bookings.payment_page',
                               booking_type=booking_type,
                               item_id=item_id,
                               passengers=passengers,
                               selected_seats=selected_seats))
    
    @booking_bp.route('/api/booked-seats/<booking_type>/<item_id>')
    def api_booked_seats(booking_type, item_id):
        """API endpoint to get booked seats for an item."""
        if booking_type not in ['flight', 'train', 'bus']:
            return jsonify({'error': 'Invalid booking type'}), 400
        
        booked_seats = _booking_model.get_booked_seats(item_id, booking_type)
        return jsonify({'booked_seats': list(booked_seats)})
    
    @booking_bp.route('/download-ticket/<booking_id>')
    @login_required
    def download_ticket(booking_id):
        """Download QR code ticket for a booking."""
        if not _ticket_service:
            flash('Ticket service is not available.', 'error')
            return redirect(url_for('bookings.booking_details', booking_id=booking_id))
        
        # Get booking
        booking = _booking_model.find_by_booking_id(booking_id)
        if not booking:
            flash('Booking not found.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        # Verify ownership
        if str(booking['user_id']) != session['user_id']:
            flash('Access denied.', 'error')
            return redirect(url_for('bookings.booking_history'))
        
        # Check if ticket already exists
        ticket_path = _ticket_service.get_ticket_path(booking_id)
        
        if not ticket_path:
            # Generate new ticket
            user_data = {
                'name': session.get('user_name', 'Guest'),
                'email': session.get('user_email', 'N/A')
            }
            if _user_model:
                user = _user_model.find_by_id(session['user_id'])
                if user:
                    user_data = user
            
            # Get base URL for QR code
            base_url = request.url_root.rstrip('/')
            ticket_path = _ticket_service.generate_ticket_pdf(booking, user_data, base_url=base_url)
        
        if ticket_path:
            return send_file(
                ticket_path,
                as_attachment=True,
                download_name=f"TravelGo_Ticket_{booking_id}.pdf",
                mimetype='application/pdf'
            )
        else:
            flash('Failed to generate ticket.', 'error')
            return redirect(url_for('bookings.booking_details', booking_id=booking_id))
    
    @booking_bp.route('/verify-ticket/<booking_id>')
    def verify_ticket(booking_id):
        """Verify a ticket via QR scan - public endpoint."""
        booking = _booking_model.find_by_booking_id(booking_id)
        
        if not booking:
            return render_template('verify_ticket.html', 
                                 valid=False, 
                                 message='Booking not found')
        
        # Get verification hash from query params for extra validation
        verify_hash = request.args.get('h')
        
        verification_result = {
            'valid': True,
            'booking_id': booking_id,
            'type': booking.get('type', 'N/A').capitalize(),
            'status': booking.get('status', 'N/A'),
            'passengers': booking.get('passengers', 1),
            'additional_info': booking.get('additional_info', {})
        }
        
        # If hash provided, verify it
        if verify_hash and _ticket_service:
            is_authentic = _ticket_service.verify_ticket(
                booking_id, 
                str(booking['user_id']), 
                verify_hash
            )
            verification_result['authenticated'] = is_authentic
        
        return render_template('verify_ticket.html', **verification_result)
    
    @booking_bp.route('/api/verify-ticket/<booking_id>')
    def api_verify_ticket(booking_id):
        """API endpoint to verify a ticket."""
        booking = _booking_model.find_by_booking_id(booking_id)
        
        if not booking:
            return jsonify({
                'valid': False,
                'message': 'Booking not found'
            }), 404
        
        return jsonify({
            'valid': True,
            'booking_id': booking_id,
            'type': booking.get('type', 'N/A'),
            'status': booking.get('status', 'N/A'),
            'passengers': booking.get('passengers', 1)
        })
    
    @booking_bp.route('/get-qr/<booking_id>')
    @login_required
    def get_qr_code(booking_id):
        """Get QR code image for a booking."""
        if not _ticket_service:
            return jsonify({'error': 'Ticket service unavailable'}), 500
        
        booking = _booking_model.find_by_booking_id(booking_id)
        if not booking:
            return jsonify({'error': 'Booking not found'}), 404
        
        # Verify ownership
        if str(booking['user_id']) != session['user_id']:
            return jsonify({'error': 'Access denied'}), 403
        
        # Get base URL for QR code
        base_url = request.url_root.rstrip('/')
        qr_base64 = _ticket_service.get_qr_base64(booking, base_url=base_url)
        return jsonify({'qr_code': qr_base64, 'booking_id': booking_id})
    
    @booking_bp.route('/payment/<booking_type>/<item_id>')
    @login_required
    def payment_page(booking_type, item_id):
        """Display payment page before confirming booking."""
        if booking_type not in ['flight', 'train', 'bus', 'hotel']:
            flash('Invalid booking type.', 'error')
            return redirect(url_for('index'))
        
        # Get item details
        item = None
        if booking_type == 'flight':
            item = _flight_model.find_by_id(item_id)
        elif booking_type == 'train':
            item = _train_model.find_by_id(item_id)
        elif booking_type == 'bus':
            item = _bus_model.find_by_id(item_id)
        elif booking_type == 'hotel':
            item = _hotel_model.find_by_id(item_id)
        
        if not item:
            flash('Item not found.', 'error')
            return redirect(url_for('index'))
        
        item['_id'] = str(item['_id'])
        
        passengers = request.args.get('passengers', 1, type=int)
        selected_seats = request.args.get('selected_seats', '')
        check_in = request.args.get('check_in', '')
        check_out = request.args.get('check_out', '')
        nights = request.args.get('nights', 1, type=int)
        
        # Calculate total price
        if booking_type == 'hotel':
            total_price = item['price_per_night'] * passengers * nights
        else:
            total_price = item['price'] * passengers
        
        return render_template('payment.html',
                             booking_type=booking_type,
                             item=item,
                             passengers=passengers,
                             total_price=total_price,
                             selected_seats=selected_seats,
                             check_in=check_in,
                             check_out=check_out,
                             nights=nights)
    
    @booking_bp.route('/process-payment', methods=['POST'])
    @login_required
    def process_payment():
        """Process payment and create booking."""
        booking_type = request.form.get('booking_type', '')
        item_id = request.form.get('item_id', '')
        passengers = int(request.form.get('passengers', 1))
        total_price = float(request.form.get('total_price', 0))
        payment_method = request.form.get('payment_method', '')
        selected_seats = request.form.get('selected_seats', '')
        check_in = request.form.get('check_in', '')
        check_out = request.form.get('check_out', '')
        nights = int(request.form.get('nights', 1))
        
        if booking_type not in ['flight', 'train', 'bus', 'hotel']:
            flash('Invalid booking type.', 'error')
            return redirect(url_for('index'))
        
        # Build payment info (never store full card details)
        payment_info = {
            'method': payment_method,
            'status': 'completed',
            'amount': total_price
        }
        if payment_method == 'upi':
            upi_id = request.form.get('upi_id', '')
            # Mask UPI ID for storage
            parts = upi_id.split('@')
            if len(parts) == 2 and len(parts[0]) > 2:
                masked = parts[0][:2] + '*' * (len(parts[0]) - 2) + '@' + parts[1]
            else:
                masked = upi_id
            payment_info['upi_masked'] = masked
            payment_info['upi_app'] = request.form.get('upi_app', '')
        elif payment_method == 'card':
            card_num = request.form.get('card_number', '').replace(' ', '')
            payment_info['card_last4'] = card_num[-4:] if len(card_num) >= 4 else '****'
            payment_info['card_name'] = request.form.get('card_name', '')
        elif payment_method == 'netbanking':
            bank = request.form.get('bank', '') or request.form.get('other_bank', '')
            payment_info['bank'] = bank
        
        # Get item & create booking based on type
        item = None
        additional_info = {}
        
        if booking_type == 'flight':
            item = _flight_model.find_by_id(item_id)
            if not item:
                flash('Flight not found.', 'error')
                return redirect(url_for('flights.flights'))
            
            if selected_seats:
                seat_list = [s.strip() for s in selected_seats.split(',') if s.strip()]
                # Verify seats still available
                booked = _booking_model.get_booked_seats(item_id, 'flight')
                for seat in seat_list:
                    if seat in booked:
                        flash(f'Seat {seat} is no longer available.', 'error')
                        return redirect(url_for('flights.flights'))
                additional_info['seat_numbers'] = seat_list
            
            if not _flight_model.decrease_seats(item_id, passengers):
                flash('Booking failed due to seat availability.', 'error')
                return redirect(url_for('flights.flights'))
            
            additional_info.update({
                'provider_name': item.get('provider_name', item.get('airline', 'N/A')),
                'airline': item.get('provider_name', item.get('airline', 'N/A')),
                'source': item['source'],
                'destination': item['destination'],
                'departure_time': item.get('departure_time', 'N/A'),
                'departure_date': item.get('departure_date', 'N/A'),
                'arrival_time': item.get('arrival_time', 'N/A')
            })
        
        elif booking_type == 'train':
            item = _train_model.find_by_id(item_id)
            if not item:
                flash('Train not found.', 'error')
                return redirect(url_for('trains.trains'))
            
            if selected_seats:
                seat_list = [s.strip() for s in selected_seats.split(',') if s.strip()]
                booked = _booking_model.get_booked_seats(item_id, 'train')
                for seat in seat_list:
                    if seat in booked:
                        flash(f'Seat {seat} is no longer available.', 'error')
                        return redirect(url_for('trains.trains'))
                additional_info['seat_numbers'] = seat_list
            
            if not _train_model.decrease_seats(item_id, passengers):
                flash('Booking failed due to seat availability.', 'error')
                return redirect(url_for('trains.trains'))
            
            additional_info.update({
                'provider_name': item.get('provider_name', item.get('train_name', 'N/A')),
                'train_name': item.get('provider_name', item.get('train_name', 'N/A')),
                'train_number': item.get('train_number', 'N/A'),
                'source': item['source'],
                'destination': item['destination'],
                'departure_time': item.get('departure_time', 'N/A'),
                'departure_date': item.get('departure_date', 'N/A')
            })
        
        elif booking_type == 'bus':
            item = _bus_model.find_by_id(item_id)
            if not item:
                flash('Bus not found.', 'error')
                return redirect(url_for('buses.buses'))
            
            if selected_seats:
                seat_list = [s.strip() for s in selected_seats.split(',') if s.strip()]
                booked = _booking_model.get_booked_seats(item_id, 'bus')
                for seat in seat_list:
                    if seat in booked:
                        flash(f'Seat {seat} is no longer available.', 'error')
                        return redirect(url_for('buses.buses'))
                additional_info['seat_numbers'] = seat_list
            
            if not _bus_model.decrease_seats(item_id, passengers):
                flash('Booking failed due to seat availability.', 'error')
                return redirect(url_for('buses.buses'))
            
            additional_info.update({
                'provider_name': item.get('provider_name', item.get('operator', 'N/A')),
                'operator': item.get('provider_name', item.get('operator', 'N/A')),
                'bus_type': item.get('bus_type', 'N/A'),
                'source': item['source'],
                'destination': item['destination'],
                'departure_time': item.get('departure_time', 'N/A'),
                'departure_date': item.get('departure_date', 'N/A')
            })
        
        elif booking_type == 'hotel':
            item = _hotel_model.find_by_id(item_id)
            if not item:
                flash('Hotel not found.', 'error')
                return redirect(url_for('hotels.hotels'))
            
            if not _hotel_model.decrease_rooms(item_id, passengers):
                flash('Booking failed. Not enough rooms.', 'error')
                return redirect(url_for('hotels.hotels'))
            
            actual_price = item['price_per_night'] * passengers * nights
            total_price = actual_price
            
            additional_info.update({
                'hotel_name': item.get('hotel_name', item.get('name', 'N/A')),
                'city': item['city'],
                'check_in': check_in,
                'check_out': check_out,
                'check_in_date': check_in,
                'check_out_date': check_out,
                'nights': nights,
                'rating': item.get('rating', 'N/A')
            })
        
        # Create booking with payment info
        booking = _booking_model.create_booking(
            user_id=session['user_id'],
            booking_type=booking_type,
            reference_id=item_id,
            passengers=passengers,
            total_price=total_price,
            additional_info=additional_info,
            payment_info=payment_info
        )
        
        # Generate invoice
        invoice_path = None
        if _invoice_service:
            user_data = {
                'name': session.get('user_name', 'N/A'),
                'email': session.get('user_email', 'N/A')
            }
            if _user_model:
                user = _user_model.find_by_id(session['user_id'])
                if user:
                    user_data = user
            invoice_path = _invoice_service.generate_invoice(booking, user_data)
            _booking_model.set_invoice_path(str(booking['_id']), invoice_path)
        
        # Send confirmation email
        if _email_service:
            _email_service.send_booking_confirmation(
                session['user_email'],
                session['user_name'],
                booking,
                invoice_path
            )
        
        seats_msg = ''
        if selected_seats:
            seats_msg = f' Seat(s): {selected_seats}.'
        flash(f'Payment successful! Booking confirmed.{seats_msg} Booking ID: {booking["booking_id"]}', 'success')
        return redirect(url_for('bookings.booking_details', booking_id=booking['booking_id']))
    
    return booking_bp


def generate_seat_layout(booked_seats):
    """Generate seat layout data structure."""
    layout = []
    rows = ['1', '2', '3', '4', '5', '6', '7', '8']
    cols_left = ['A', 'B', 'C']
    cols_right = ['D', 'E', 'F']
    
    for row in rows:
        row_data = {
            'row': row,
            'left': [],
            'right': []
        }
        for col in cols_left:
            seat_id = f"{col}{row}"
            row_data['left'].append({
                'id': seat_id,
                'status': 'booked' if seat_id in booked_seats else 'available'
            })
        for col in cols_right:
            seat_id = f"{col}{row}"
            row_data['right'].append({
                'id': seat_id,
                'status': 'booked' if seat_id in booked_seats else 'available'
            })
        layout.append(row_data)
    
    return layout
