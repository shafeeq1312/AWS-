from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from datetime import datetime, timedelta
import secrets

auth_bp = Blueprint('auth', __name__)

def login_required(f):
    """Decorator to require login for routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def init_auth_routes(user_model, notification_service):
    """Initialize auth routes with dependencies."""
    
    @auth_bp.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            name = request.form.get('name')
            email = request.form.get('email')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            
            # Validation
            if not all([name, email, password, confirm_password]):
                flash('All fields are required.', 'error')
                return render_template('register.html')
            
            if password != confirm_password:
                flash('Passwords do not match.', 'error')
                return render_template('register.html')
            
            if len(password) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return render_template('register.html')
            
            if user_model.email_exists(email):
                flash('Email already registered.', 'error')
                return render_template('register.html')
            
            # Create user
            user_id = user_model.create_user(name, email, password)
            
            # Send welcome notification
            notification_service.send_welcome_email(email, name)
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('auth.login'))
        
        return render_template('register.html')
    
    @auth_bp.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form.get('email')
            password = request.form.get('password')
            
            if not all([email, password]):
                flash('Please enter email and password.', 'error')
                return render_template('login.html')
            
            user = user_model.verify_password(email, password)
            
            if user:
                session['user_id'] = str(user['_id'])
                session['user_name'] = user['name']
                session['user_email'] = user['email']
                session.permanent = True
                
                flash(f'Welcome back, {user["name"]}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password.', 'error')
        
        return render_template('login.html')
    
    @auth_bp.route('/logout')
    def logout():
        session.clear()
        flash('You have been logged out.', 'info')
        return redirect(url_for('index'))
    
    @auth_bp.route('/profile')
    @login_required
    def profile():
        user = user_model.find_by_id(session['user_id'])
        return render_template('profile.html', user=user)
    
    @auth_bp.route('/forgot-password', methods=['GET', 'POST'])
    def forgot_password():
        if request.method == 'POST':
            email = request.form.get('email', '').strip().lower()
            
            if not email:
                flash('Please enter your email address.', 'error')
                return render_template('forgot_password.html')
            
            user = user_model.find_by_email(email)
            
            if user:
                # Generate reset token
                token = secrets.token_urlsafe(32)
                expires_at = datetime.utcnow() + timedelta(hours=1)
                user_model.set_reset_token(email, token, expires_at)
                
                # For demo: show the reset link directly (in production, send via email)
                reset_url = url_for('auth.reset_password', token=token, _external=True)
                flash(f'Password reset link (demo mode): {reset_url}', 'info')
                
                # Try to send email if service available
                if notification_service:
                    try:
                        notification_service.send_password_reset_email(email, reset_url)
                        flash('Password reset link has been sent to your email.', 'success')
                    except:
                        pass
            else:
                # Don't reveal if email exists or not for security
                flash('If an account exists with this email, a reset link will be sent.', 'info')
            
            return redirect(url_for('auth.login'))
        
        return render_template('forgot_password.html')
    
    @auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
    def reset_password(token):
        user = user_model.find_by_reset_token(token)
        
        if not user:
            flash('Invalid or expired reset link.', 'error')
            return redirect(url_for('auth.forgot_password'))
        
        # Check if token is expired
        if user.get('reset_token_expires') and user['reset_token_expires'] < datetime.utcnow():
            flash('Reset link has expired. Please request a new one.', 'error')
            return redirect(url_for('auth.forgot_password'))
        
        if request.method == 'POST':
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            
            if not password or not confirm_password:
                flash('Please fill in all fields.', 'error')
                return render_template('reset_password.html', token=token)
            
            if password != confirm_password:
                flash('Passwords do not match.', 'error')
                return render_template('reset_password.html', token=token)
            
            if len(password) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return render_template('reset_password.html', token=token)
            
            # Update password and clear token
            user_model.update_password(str(user['_id']), password)
            user_model.set_reset_token(user['email'], None, None)
            
            flash('Password has been reset successfully! Please login.', 'success')
            return redirect(url_for('auth.login'))
        
        return render_template('reset_password.html', token=token)
    
    return auth_bp
