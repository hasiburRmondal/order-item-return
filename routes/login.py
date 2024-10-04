import re
import hashlib
from flask import render_template, redirect, request, url_for, flash
from models import db, ShopifyOwner, RoleEnum
from flask import Blueprint
from flask_login import login_user, logout_user, login_required

login_blueprint = Blueprint('login', __name__)

# Function to validate email format
def is_valid_email(email):
    # Regular expression for validating an Email
    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(email_regex, email) is not None

# Login route
@login_blueprint.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['username']
        password = request.form['password']

        # Check if the email and password are empty
        if not email or not password:
            flash('Email and password are required.', 'danger')
            return redirect(url_for('login.login'))
        
        # Check if the email is valid
        if not is_valid_email(email):
            flash('Invalid email format. Please enter a valid email address.', 'danger')
            return redirect(url_for('login.login'))

        # Hash the password with MD5
        hashed_password = hashlib.md5(password.encode()).hexdigest()

        # Check if the email and hashed password match any entry
        shopOwner = ShopifyOwner.query.filter_by(email=email, password=hashed_password).first()
        print("shopOwner", shopOwner)
        print("shopOwner", shopOwner.role)
        
        if shopOwner:  # Check if the shop exists
            # Log in the user
            login_user(shopOwner)
            
            if shopOwner.role == RoleEnum.ADMIN:  # Check the user's role
                flash('Login successful. Welcome!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Need Admin Access.', 'danger')
                return redirect(url_for('login.login'))  # Redirect for non-admin users
                
        flash('Invalid email or password. Please try again.', 'danger')
        return redirect(url_for('login.login'))
    
    return render_template('login.html')

# Logout route
@login_blueprint.route('/logout')
@login_required
def logout():
    # Log out the user
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login.login'))

# Registration route
@login_blueprint.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        # Validate email format
        if not is_valid_email(email):
            flash('Invalid email format. Please enter a valid email address.', 'danger')
            return redirect(url_for('login.register'))

        # Hash the password with MD5
        hashed_password = hashlib.md5(password.encode()).hexdigest()

        # Check if the email already exists
        existing_user = ShopifyOwner.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please log in.', 'danger')
            return redirect(url_for('login.login'))

        # Create a new ShopifyOwner instance
        new_user = ShopifyOwner(email=email, password=hashed_password, role='user')
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('login.login'))

    return render_template('register.html')  # Render the registration template
