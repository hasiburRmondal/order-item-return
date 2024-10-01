from flask import Flask, render_template, request, jsonify, redirect, session, url_for, flash
from flask_cors import CORS  # Import CORS for Cross-Origin Resource Sharing
import os  # Import os for generating a random secret key
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, ShopifyOwner, RoleEnum, ReturnRequest
from sqlalchemy import create_engine
from sqlalchemy_utils import database_exists, create_database
from config import Config
from flask_migrate import Migrate
from flask_mail import Mail, Message
from mail_extensions import mail
import shopify
from setup_shopify_session import shopify_api_session
from shopify_image_service import get_line_item_images
from cache_config import init_cache, cache


# Import Blueprints
from routes.login import login_blueprint as login_blueprint
from routes.all_orders import all_orders as all_orders_blueprint
from routes.return_request import return_request_bp as return_request_blueprint
from routes.return_status import return_status_bp as return_status_blueprint
from routes.view_return_process import return_process_bp as return_process_blueprint
from routes.refund_process import refund_process_bp as refund_process_blueprint


app = Flask(__name__)

migrate = Migrate(app, db)

# Configure the application
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/order_return_request'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.urandom(24)  # Set a random secret key

# Enable CORS
CORS(app)


# Configure the app with Flask-Mail settings
app.config.update(
    MAIL_SERVER='smtp.gmail.com',
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USERNAME=Config.MAIL_USERNAME,  # Your email address
    MAIL_PASSWORD=Config.MAIL_PASSWORD,  # Your email password
    MAIL_DEFAULT_SENDER=Config.MAIL_DEFAULT_SENDER
)

# Register blueprints
app.register_blueprint(login_blueprint)
app.register_blueprint(all_orders_blueprint)
app.register_blueprint(return_request_blueprint)
app.register_blueprint(return_status_blueprint)
app.register_blueprint(return_process_blueprint)
app.register_blueprint(refund_process_blueprint)

# Initialize extensions with app
mail.init_app(app)

# Initialize the database with the Flask app
db.init_app(app)

# Initialize cache
init_cache(app)

# Initialize LoginManager
login_manager = LoginManager()
login_manager.init_app(app)

# Define user loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    # Use the current session to get the user
    session = db.session
    return session.get(ShopifyOwner, user_id)

def create_database_if_not_exists():
    engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'])
    if not database_exists(engine.url):
        create_database(engine.url)

# with app.app_context():
#     create_database_if_not_exists()
#     db.create_all()

@app.route('/')
@cache.cached(timeout=300)
def index():
    return redirect(url_for('login.login'))
    


@app.route('/dashboard')
@cache.cached(timeout=300)
@login_required
def dashboard():

    shopify_api_session()

    user = current_user

    # Check if the user is authenticated
    if not user.is_authenticated:
        flash('You are not authorized to access this page.', 'error')
        return redirect(url_for('login.login'))

    # Now we can safely check the role
    if user.role != RoleEnum.ADMIN:
        flash('You are not authorized to access this page.', 'error')
        return redirect(url_for('login.login'))
    
    # ===================== Fetch all return requests - Start ======================
    return_requests = ReturnRequest.query.order_by(ReturnRequest.created_at.desc()).limit(10).all()

    # Prepare a dictionary to hold order images for each return request
    order_images = {}

    # Fetch line item images for each return request
    for request in return_requests:
        images_result = get_line_item_images(request.order_id)  # Use the order ID from the request
        if 'error' not in images_result:
            order_images[request.order_id] = images_result['images']  # Store images by order ID
        else:
            order_images[request.order_id] = []  # No images found or error occurred

    # Example: Retrieve the shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency
    # ===================== Fetch all return requests - End ======================

    return render_template('index.html', return_requests=return_requests, order_images=order_images, shop_currency=shop_currency)



if __name__ == '__main__':
    app.run(debug=True)
