from flask import Flask, jsonify
import requests

# Configuration
SHOPIFY_API_KEY = 'abdb93df284bea055fd0091ffcc80ff7'
SHOPIFY_API_SECRET = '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'
SHOPIFY_SHOP_NAME = 'tprintcopy'  # without .myshopify.com
SHOPIFY_API_VERSION = '2024-01'  # Update this as needed

app = Flask(__name__)

@app.route('/all_orders', methods=['GET'])
def get_orders():
    url = f'https://{SHOPIFY_SHOP_NAME}.myshopify.com/admin/api/{SHOPIFY_API_VERSION}/orders.json'
    
    headers = {
        "X-Shopify-Access-Token": SHOPIFY_API_SECRET,
        "Content-Type": "application/json"
    }
    print(SHOPIFY_API_SECRET)
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        orders = response.json()  # Get the JSON response
        return jsonify(orders)    # Return orders as JSON
    else:
        return jsonify({'error': response.json()}), response.status_code

if __name__ == '__main__':
    app.run(debug=True)
