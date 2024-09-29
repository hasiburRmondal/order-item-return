from flask import Flask, render_template, request, jsonify, redirect, session, url_for, flash
from flask_cors import CORS  # Import CORS
import requests
import os  # Import os for generating a random secret key
from flask_migrate import Migrate
from urllib.parse import quote
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from models import db, OrderReturn, LineItemStatus
import base64




app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/order_return_request'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.secret_key = os.urandom(24)  # Set a random secret key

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


def get_order_transactions(order_number):

    order_id = get_shopify_orders_id(order_number)

    if not order_id:
        raise Exception(f"No valid order ID found for order number: {order_number}")

    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}/transactions.json"
    # print("URL:",url)
    
    response = requests.get(url, headers={'X-Shopify-Access-Token': ACCESS_TOKEN})

    # print("Response:",response.json())
    if response.status_code == 200:
        transactions = response.json().get('transactions', [])
        # print(f"Transactions: {transactions}")
        if transactions:
            # Assuming we take the gateway from the first transaction
            gateway = transactions[0].get('gateway', 'Unknown')
            print(f"Gateway used: {gateway}")
            return gateway
        else:
            raise Exception("No transactions found for this order.")
    else:
        raise Exception(f"Failed to fetch transactions: {response.text}")
    

import requests

def get_original_transaction(order_id):
    """
    Fetch the original transaction ID for a given Shopify order.
    
    Args:
    - order_id: The Shopify order ID.
    
    Returns:
    - The ID of the original transaction if found, otherwise None.
    """
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}/transactions.json"
    
    headers = {
        'X-Shopify-Access-Token': ACCESS_TOKEN
    }
    
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        transactions = response.json().get('transactions', [])
        # Find the 'sale' transaction type (this is usually the original transaction)
        for transaction in transactions:
            if transaction['kind'] == 'sale':
                return transaction['id']  # Return the original transaction ID
        
        print("No 'sale' transaction found.")
        return None
    else:
        raise Exception(f"Failed to fetch transactions: {response.text}")



def refund_price(order, total_price, refund_items, location_id, note=""):
    """
    Process a refund for the specified order with line items, notes, and restock location.
    
    Args:
    - order: Order object that contains Shopify order details.
    - total_price: Total refund amount.
    - refund_items: A list of dicts containing 'line_item_id', 'quantity', and 'restock_type'.
    - note: Optional note to add to the refund.
    - location_id: The location where the items should be restocked.
    """
    
    # Log the Shopify Order ID for debugging
    print("order.shopify_order_id:", order.shopify_order_id)

    # Fetch the internal Shopify Order ID used for refunds
    order_refund_id = get_shopify_orders_id(order.shopify_order_id)
    
    # Retrieve the gateway and the original transaction for the refund
    gateway = get_order_transactions(order.shopify_order_id)
    original_transaction = get_original_transaction(order.shopify_order_id)  # Fetch the original transaction ID

    # Print the gateway and original transaction (if available)
    print(f"Gateway used: {gateway}, Original Transaction ID: {original_transaction}")

    # Ensure the location_id is set when restocking items
    if any(item['restock_type'] != 'no_restock' for item in refund_items) and not location_id:
        raise Exception("You need to set a location to restock items.")

    # Prepare refund data with line items, restock options, location, and parent transaction
    refund_data = {
        "refund": {
            "refund_line_items": [
                {
                    "line_item_id": item['line_item_id'],
                    "quantity": item['quantity'],
                    "restock_type": item.get('restock_type', "no_restock"),  # Default to "no_restock"
                    "location_id": location_id if item.get('restock_type', "no_restock") != "no_restock" else None
                }
                for item in refund_items
            ],
            "transactions": [{
                "amount": total_price,  # Amount to be refunded
                "kind": "refund",  # Transaction type (refund)
                "gateway": gateway  # Payment gateway used for the transaction
            }],
            "note": note  # Add any custom note regarding the refund
        }
    }

    # If the original transaction is required but missing for the bogus gateway
    if gateway not in ['store-credit', 'exchange-credit', 'cash']:
        if not original_transaction:
            # Handle test orders using the bogus gateway
            print("No original transaction found; proceeding as test order.")
        else:
            refund_data["refund"]["transactions"][0]["parent_id"] = original_transaction

    # Construct the refund URL using the Shopify store's URL and API version
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_refund_id}/refunds.json"
    print("URL for refund:", url)

    # Headers for authentication
    headers = {
        'X-Shopify-Access-Token': ACCESS_TOKEN,
        'Content-Type': 'application/json'
    }

    print("Refund Data:", refund_data)

    # Make the request to Shopify API to process the refund
    response = requests.post(url, headers=headers, json=refund_data)

    # Print the response for debugging
    print("Response:", response.json())

    # Raise an exception if the refund fails
    if response.status_code != 201:
        raise Exception(f"Failed to process refund: {response.text}")
    else:
        print("Refund processed successfully.")



def get_shopify_orders_restock(order_number):
    """Fetch Shopify order by order number."""

    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/orders.json?name={order_number}"
   
    response = requests.get(url, headers={'X-Shopify-Access-Token': ACCESS_TOKEN})

    if response.status_code == 200:
        orders_data = response.json()
        if 'orders' in orders_data and len(orders_data['orders']) > 0:
            return orders_data['orders'][0]  # Return the first matching order
        else:
            return None
    else:
        raise Exception(f"Failed to fetch Shopify orders: {response.text}")


def restock_product(line_items, restock_quantity):
    """Restock the specified line items in Shopify."""
    for item in line_items:
        variant_id = item['variant_id']
        inventory_item_id = item['inventory_item_id']

        # First, get the location ID where the inventory is stored
        location_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/locations.json"
        location_response = requests.get(location_url, headers={
            'X-Shopify-Access-Token': ACCESS_TOKEN
        })

        if location_response.status_code != 200:
            raise Exception(f"Failed to retrieve location: {location_response.text}")
        
        locations = location_response.json().get('locations', [])
        if not locations:
            raise Exception("No locations found.")
        
        # Assuming we're using the first location for now
        location_id = locations[0]['id']

        # Adjust inventory level at the specified location
        inventory_adjust_url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/inventory_levels/adjust.json"
        inventory_adjust_data = {
            "location_id": location_id,
            "inventory_item_id": inventory_item_id,
            "available_adjustment": restock_quantity  # Adjust by this quantity
        }

        response = requests.post(inventory_adjust_url, json=inventory_adjust_data, headers={
            'X-Shopify-Access-Token': ACCESS_TOKEN,
            'Content-Type': 'application/json'
        })

        if response.status_code != 200:
            raise Exception(f"Failed to restock product variant {variant_id}: {response.text}")


import requests

def get_shopify_location_id():
    """Fetch the default location ID from the Shopify store."""
    url = f"https://{SHOP_URL}/admin/api/{API_VERSION}/locations.json"
    headers = {'X-Shopify-Access-Token': ACCESS_TOKEN}

    try:
        response = requests.get(url, headers=headers)
        
        # Check if the request was successful
        if response.status_code == 200:
            locations = response.json().get('locations', [])
            if locations:
                return locations[0]['id']  # Return the ID of the first location
            else:
                print("No locations found in the Shopify store.")
                return None
        else:
            print(f"Error fetching locations: {response.status_code} - {response.text}")
            return None
    except requests.RequestException as e:
        print(f"Request failed: {str(e)}")
        return None



@app.route('/approve-item/<order_number>', methods=['POST'])
def approve_item(order_number):
    """Approve a line item for restocking and refund."""
    
    line_item_id = request.form.get('line_item')
    restock_quantity = int(request.form.get('restock_quantity'))
    note = request.form.get('note', "")  # Optionally include a note

    # Fetch the order from your local database
    order = OrderReturn.query.filter_by(order_number=order_number).first()
    if not order:
        return jsonify(message="Order not found."), 404

    # Fetch the Shopify order using the provided order number
    try:
        shopify_order = get_shopify_orders_restock(order_number)
    except Exception as e:
        return jsonify(message=str(e)), 500

    # Check if shopify_order is valid and contains 'line_items'
    if not shopify_order or 'line_items' not in shopify_order:
        print("Invalid Shopify order structure:", shopify_order)
        return jsonify(message="Invalid Shopify order structure."), 500

    # Find the specific line item by its ID
    shopify_line_item = next((li for li in shopify_order['line_items'] if str(li['id']) == line_item_id), None)

    if not shopify_line_item:
        return jsonify(message="Line item not found in Shopify order."), 404

    price = float(shopify_line_item['price'])
    total_price = price * restock_quantity

    # Fetch the location ID from the Shopify API
    location_id = get_shopify_location_id()  # Implement this function to get the location ID

    if not location_id:
        return jsonify(message="No valid location ID found for restocking."), 500

    try:
        # Prepare refund items with location_id
        refund_items = [{
            'line_item_id': line_item_id,
            'quantity': restock_quantity,
            'restock_type': 'return'  # Adjust this as necessary
        }]
        
        # Call the updated refund function that handles refund line items and notes
        refund_price(order, total_price, refund_items, location_id, note)

        # Call the restock logic
        restock_product([shopify_line_item], restock_quantity, location_id)

        # Store the line item approval status in the database
        line_item_status = LineItemStatus(
            order_return_id=order.id,
            line_item=line_item_id,
            status='approved',
            restock_quantity=restock_quantity
        )
        db.session.add(line_item_status)
        db.session.commit()

        return jsonify(message="Line item approved and processed successfully.")
    except Exception as e:
        db.session.rollback()
        return jsonify(message=str(e)), 500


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

    db.session.add(line_item_status)
    db.session.commit()

    return jsonify(message=f"Line item {line_item_id} rejected successfully.")

# ------------------- Form Data Return & Refund = End --------------------------------------------#


if __name__ == '__main__':
    app.run(debug=True)
