from flask import Flask, render_template, request
from flask_cors import CORS  # Import CORS
import requests

app = Flask(__name__)
CORS(app)  # Allow all origins by default

# Shopify API credentials
SHOP_URL = "https://shopiyplus.myshopify.com/"
API_VERSION = "2024-01"  # Ensure to use the appropriate version
ACCESS_TOKEN = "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"  # Shopify access token

# Helper function to fetch orders from Shopify
def get_shopify_orders():
    try:
        url = f"{SHOP_URL}/admin/api/{API_VERSION}/orders.json"
        headers = {"X-Shopify-Access-Token": ACCESS_TOKEN}
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raises HTTPError for bad responses
        return response.json().get('orders', [])
    except requests.RequestException as e:
        print(f"Error fetching orders: {e}")
        return []

# Helper function to fetch specific order line items
def get_order_line_items(order_id):
    url = f"{SHOP_URL}/admin/api/{API_VERSION}/orders/{order_id}.json"
    headers = {
        "X-Shopify-Access-Token": ACCESS_TOKEN
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json().get('order', {}).get('line_items', [])
    else:
        return []

@app.route('/', methods=['GET', 'POST'])
def dynamic_form():
    orders = get_shopify_orders()  # Fetch orders from Shopify

    selected_order = None
    selected_line_item = None

    if request.method == 'POST':
        # Get the selected order ID and line item ID from form submission
        selected_order_id = request.form.get('order')
        selected_line_item_id = request.form.get('line_item')

        # Find the selected order
        if selected_order_id:
            selected_order = next((order for order in orders if str(order['id']) == selected_order_id), None)
            if selected_order:
                # Get line items of selected order
                line_items = get_order_line_items(selected_order_id)
                selected_line_item = next((item for item in line_items if str(item['id']) == selected_line_item_id), None)
    
    return render_template('form.html', orders=orders, selected_order=selected_order, selected_line_item=selected_line_item)

@app.route('/orders', methods=['GET'])
def orders():
    orders = get_shopify_orders()
    return {'orders': orders}


if __name__ == '__main__':
    app.run(debug=True)
