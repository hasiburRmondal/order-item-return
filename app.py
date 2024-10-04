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



# Import Blueprints
from routes.login import login_blueprint as login_blueprint
from routes.all_orders import all_orders as all_orders_blueprint
from routes.return_request import return_request_bp as return_request_blueprint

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

# Initialize extensions with app
mail.init_app(app)

# Initialize the database with the Flask app
db.init_app(app)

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

# @login_required
@app.route('/')
def index():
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

    # Example: Retrieve the shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency

    # Set up Shopify API connection
    shopify.ShopifyResource.set_site(f"https://{Config.SHOP_NAME}/admin/api/{Config.API_VERSION}")
    shopify.ShopifyResource.set_user(Config.SHOPIFY_API_KEY)
    shopify.ShopifyResource.set_password(Config.ACCESS_TOKEN)

    # Fetch product images and prices from Shopify
    product_details = {}

    # Iterate through return requests to fetch product details
    for return_request in return_requests:
        try:
            # Fetch the order from Shopify API
            shopify_order = shopify.Order.find(return_request.order_id)

            if shopify_order:
                # Fetch line item data, assuming line_item_id is a valid key
                if shopify_order.line_items:  # Ensure there are line items in the order
                    for line_item in shopify_order.line_items:
                        shopify_product = shopify.Product.find(line_item.product_id)

                        if shopify_product:
                            # Fetch the product image URL
                            product_image = shopify_product.image.src if shopify_product.image else None

                            # Store image URL and price in the product_details dictionary
                            product_details[line_item.product_id] = {
                                'price': line_item.price,  # Assuming `price` gives the line item price
                                'image': product_image     # Adding product image URL
                            }

                            break  # Exit the loop once we find the matching line item
                else:
                    print(f"No line items found for order_id {return_request.order_id}")

            else:
                print(f"No order found for order_id {return_request.order_id}")

        except Exception as e:
            print(f"Error fetching product details for order_id {return_request.order_id}: {e}")

        print("product_details",product_details)

    # ===================== Fetch all return requests - End ======================

    return render_template('index.html', return_requests=return_requests, product_details=product_details, shop_currency=shop_currency)




if __name__ == '__main__':
    app.run(debug=True)
