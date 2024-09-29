from flask import Flask, render_template, request, jsonify, redirect, session, url_for, flash
from flask_cors import CORS  # Import CORS
import requests
import os  # Import os for generating a random secret key
from flask_migrate import Migrate
from urllib.parse import quote
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from models import db, OrderReturn, LineItemStatus
from flask_mail import Mail, Message
from config import Config




app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/order_return_request'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.secret_key = os.urandom(24)  # Set a random secret key

app.config.from_object(Config)
mail = Mail(app)

migrate = Migrate(app, db)

db.init_app(app)

# CORS(app)  # Allow all origins by default
CORS(app, resources={r"/*": {"origins": "*"}})  # Allow all origins

# Function to create the database if it doesn't exist
def create_database_if_not_exists():
    engine = create_engine(app.config['SQLALCHEMY_DATABASE_URI'].replace('order_return_request', ''))
    db_name = app.config['SQLALCHEMY_DATABASE_URI'].split('/')[-1]
    
    # Connect to the MySQL server
    with engine.connect() as connection:
        connection.execute(text(f"CREATE DATABASE IF NOT EXISTS {db_name}"))

# Create the database and tables
# with app.app_context():
#     create_database_if_not_exists()
#     db.create_all()


# Shopify API credentials
SHOP_URL = "shopiyplus.myshopify.com"
API_VERSION = "2024-01"  # Ensure to use the appropriate version
SHOPIFY_API_KEY = "8924636b322242b3b3886288822242b3"
ACCESS_TOKEN = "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"  # Shopify access token

# Helper function to fetch orders from Shopify
def get_shopify_orders(user_email=None):
    try:
        url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders.json"
        headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
        params = {}
        
        if user_email:
            params["email"] = user_email

        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json().get('orders', [])
    except requests.RequestException as e:
        print(f"Error fetching orders: {e}")
        return []

# Helper function to fetch variant or product image
def get_variant_image(variant_id, product_id):
    try:
        url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/variants/{variant_id}.json"
        headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            image_id = response.json().get('variant', {}).get('image_id')
            if image_id:
                image_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/products/{product_id}/images/{image_id}.json"
                image_response = requests.get(image_url, headers=headers)
                if image_response.status_code == 200:
                    return image_response.json().get('image', {}).get('src')
        return get_first_product_image(product_id)
    except Exception as e:
        print(f"Error fetching variant image: {e}")
        return None

def get_first_product_image(product_id):
    try:
        url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/products/{product_id}/images.json"
        headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            images = response.json().get('images', [])
            return images[0].get('src') if images else None
    except Exception as e:
        print(f"Error fetching product image: {e}")
    return None

# Helper function to fetch specific order line items
def get_order_line_items(order_id):
    try:
        url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json"
        headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json().get('order', {}).get('line_items', [])
    except Exception as e:
        print(f"Error fetching line items: {e}")
    return []

@app.route('/', methods=['GET', 'POST'])
def dynamic_form():
    orders = get_shopify_orders()
    selected_order, selected_line_item = None, None

    if request.method == 'POST':
        selected_order_id = request.form.get('order')
        selected_line_item_id = request.form.get('line_item')
        if selected_order_id:
            selected_order = next((order for order in orders if str(order['id']) == selected_order_id), None)
            if selected_order:
                line_items = get_order_line_items(selected_order_id)
                selected_line_item = next((item for item in line_items if str(item['id']) == selected_line_item_id), None)
    
    return render_template('form.html', orders=orders, selected_order=selected_order, selected_line_item=selected_line_item)

@app.route('/orders', methods=['GET'])
def orders():
    user_email = request.args.get('email')
    orders = get_shopify_orders(user_email=user_email) if user_email else get_shopify_orders()
    return jsonify({'orders': orders})


# ------------------- Store Form Data = Start --------------------------------------------#
# Store submitted orders in session for this example
@app.route('/orders-return-list', methods=['GET', 'POST'])
def orders_return_list():
    if request.method == 'POST':
        customer_email = request.form.get('customer_email')
        order_numbers = request.form.getlist('order[]')
        line_items = request.form.getlist('line_item[]')
        quantities = request.form.getlist('quantity[]')
        reasons = request.form.getlist('reason[]')

        for order_number, line_item, quantity, reason in zip(order_numbers, line_items, quantities, reasons):
            existing_order = OrderReturn.query.filter_by(order_number=order_number).first()

            if existing_order:
                existing_line_items = existing_order.line_items.split(', ')
                existing_quantities = existing_order.quantity.split(', ')

                # Check if the line item and quantity already exist
                if line_item in existing_line_items and quantity in existing_quantities:
                    message = f"Error: Line item '{line_item}' with quantity '{quantity}' already exists. Could not approve or reject yet."
                    return redirect(f"https://{SHOP_URL}/pages/multiple-item-return?error_message={quote(message)}")
                else:
                    existing_order.line_items += f", {line_item}"
                    existing_order.quantity += f", {quantity}"
                    existing_order.reason += f", {reason}"
            else:
                new_order = OrderReturn(
                    customer_email=customer_email,
                    order_number=order_number,
                    shopify_order_id=order_number,
                    line_items=line_item,
                    quantity=quantity,
                    reason=reason
                )
                db.session.add(new_order)

        db.session.commit()

        # Redirect with success message
        message = 'Order successfully submitted!'
        return redirect(f"https://{SHOP_URL}/pages/multiple-item-return?message={quote(message)}")

    # Retrieve all orders for GET request
    orders = OrderReturn.query.all()
    return render_template('orders_return_list.html', orders=orders)

@app.route('/orders-return-list/<order_number>', methods=['GET'])
def return_order_details(order_number):
    # Fetch the order by its order number from the local database
    order = OrderReturn.query.filter_by(order_number=order_number).first()

    if order:
        # Split the line items, quantities, and reasons into lists
        line_items = order.line_items.split(', ')
        quantities = order.quantity.split(', ')
        reasons = order.reason.split(', ')

        # Fetch Shopify order by the order number to get more details (line item names, images, etc.)
        shopify_order = next((order for order in get_shopify_orders() if str(order['order_number']) == order_number), None)

        if not shopify_order:
            return "Shopify order not found", 404

        # Get the currency code from the Shopify order
        currency_code = shopify_order.get('currency', 'USD')  # Default to USD if not found

        # Combine line items, quantities, and reasons into a list of dictionaries
        order_details = []
        for item, quantity, reason in zip(line_items, quantities, reasons):
            # Match line item in Shopify order
            shopify_line_item = next((li for li in shopify_order['line_items'] if str(li['id']) == item), None)
            if shopify_line_item:
                # Get the image URL for the product or variant
                product_id = shopify_line_item['product_id']
                variant_id = shopify_line_item['variant_id']

                # Fetch variant or product image
                image_url = get_variant_image(variant_id, product_id)

                # Get the price of the line item and convert it to float
                price = float(shopify_line_item['price'])  # Convert price to float
                quantity = int(quantity)  # Convert quantity to int

                # Calculate total price for the line item
                total_price = price * quantity  # Total price calculation

                # Fetch the line item status from the database
                line_item_status = LineItemStatus.query.filter_by(order_return_id=order.id, line_item=item).first()
                status = line_item_status.status if line_item_status else "Unknown"

                order_details.append({
                    'line_item_name': shopify_line_item['name'],
                    'line_item': item,
                    'quantity': quantity,
                    'reason': reason,
                    'image_url': image_url,
                    'total_price': total_price,  # Include total price
                    'currency_code': currency_code,  # Include currency code
                    'status': status,  # Include line item status
                })

        # Render the order details page with line item names, images, and total prices
        return render_template('return_order_details.html', order=order, order_details=order_details)
    else:
        return "Order not found", 404

# ------------------- Store Form Data = End --------------------------------------------#

# ------------------- Form Data Return & Refund = Start --------------------------------------------#

# Get orddr Id from order Number - start
def get_shopify_orders_id(order_number):
    """Fetch Shopify order by order number and return the order ID."""
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders.json?name={order_number}"
    # print("get_shopify_orders_restock:", url)
    
    response = requests.get(url, headers={'X-Shopify-Access-Token': ACCESS_TOKEN})

    if response.status_code == 200:
        orders_data = response.json()
        if 'orders' in orders_data and len(orders_data['orders']) > 0:
            order = orders_data['orders'][0]  # Get the first matching order
            order_id = order.get('id')  # Extract the order ID
            # print(f"Order ID for order number {order_number}: {order_id}")
            return order_id
        else:
            print(f"No order found for order number {order_number}")
            return None
    else:
        raise Exception(f"Failed to fetch Shopify orders: {response.text}")
# Get orddr Id from order Number - end



@app.route('/approve-item/<order_number>', methods=['POST'])
def approve_item(order_number):
    line_item_id = request.form.get('line_item')
    quantity = request.form.get('restock_quantity')
    notes = request.form.get('notes')  # Get notes from the request

    print(f"Requested quantity: {quantity}")
    print(f"Line item ID: {line_item_id}")

    # Fetch the order using the order_number
    order = OrderReturn.query.filter_by(order_number=order_number).first()
    if not order:
        return jsonify(message="Order not found."), 404

    # Store the line item approval status in the database
    line_item_status = LineItemStatus(
        order_return_id=order.id,
        line_item=line_item_id,
        status='approved',
        restock_quantity=int(quantity),  # Ensure this is an integer
    )
    print(f"Line item status to be stored: {line_item_status}")

    # Get the Shopify order ID
    shopify_order_id = get_shopify_orders_id(order_number)
    print(f"Shopify Order ID: {shopify_order_id}")

    # Fetch the location ID (you may need to adjust this part)
    location_id = get_default_location_id()  # Function to retrieve default location ID

    # Prepare the refund request to Shopify
    refund_data = {
        "refund": {
            "refund_line_items": [
                {
                    "line_item_id": line_item_id,
                    "quantity": int(quantity),  # Ensure this is an integer
                    "restock_type": "return",  # Specify how to handle restocking
                    "location_id": location_id  # Add the location ID here
                }
            ],
            "note": notes  # Add any notes you want to include
        }
    }

    print(f"Refund Data: {refund_data}")

    # Send the refund request to Shopify
    shopify_api_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{shopify_order_id}/refunds.json"
    headers = {
        "Content-Type": "application/json",
        "X-Shopify-Access-Token": ACCESS_TOKEN  # Replace with your actual access token
    }

    try:
        response = requests.post(shopify_api_url, json=refund_data, headers=headers)
        response.raise_for_status()  # Raise an error for bad responses

        print(f"Refund for line item {line_item_id} processed successfully.")

        # Send email notification
        msg = Message('Order Item Approved', recipients=[order.customer_email])
        msg.body = f"Your order item {line_item_id} has been approved for restocking. Notes: {notes}"
        mail.send(msg)

        # Uncomment the following lines to commit the status to the database
        db.session.add(line_item_status)
        db.session.commit()

    except requests.exceptions.RequestException as e:
        print(f"Error processing refund: {e}")
        if response is not None:
            print(f"Response Content: {response.text}")  # Print response content for debugging
        return jsonify(message="Error processing refund with Shopify."), 500

    return redirect(url_for('return_order_details', order_number=order_number))

def get_default_location_id():
    # Function to get the default location ID
    shopify_locations_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/locations.json"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN  # Replace with your actual access token
    }

    try:
        response = requests.get(shopify_locations_url, headers=headers)
        response.raise_for_status()  # Raise an error for bad responses
        locations = response.json().get("locations", [])
        
        if locations:
            # Return the first location ID as the default
            return locations[0]["id"]  # Adjust as necessary if you have specific logic for choosing a location
        else:
            print("No locations found.")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching locations: {e}")
        return None



@app.route('/reject-item/<order_number>', methods=['POST'])
def reject_item(order_number):
    line_item_id = request.form.get('line_item')
    order = OrderReturn.query.filter_by(order_number=order_number).first()
    if not order:
        return jsonify(message="Order not found."), 404

    # Store the line item rejection status in the database
    line_item_status = LineItemStatus(
        order_return_id=order.id,
        line_item=line_item_id,
        status='rejected',
        restock_quantity=None,
    )

    # db.session.add(line_item_status)
    # db.session.commit()

    # Send email notification
    msg = Message('Order Item Rejected', recipients=[order.customer_email])
    msg.body = f"Your order item {line_item_id} has been rejected."
    # mail.send(msg)

    return redirect(url_for('return_order_details', order_number=order_number))

# ------------------- Form Data Return & Refund = End --------------------------------------------#


if __name__ == '__main__':
    app.run(debug=True)
