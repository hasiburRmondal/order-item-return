from flask import Blueprint, request, redirect, url_for, render_template
from models import ReturnRequest, db
from flask_login import login_required
from flask_mail import Message
from mail_extensions import mail
from urllib.parse import quote
from config import Config
import shopify
from datetime import datetime
from sqlalchemy import or_

return_request_bp = Blueprint('return_request', __name__)


@return_request_bp.route('/return-request', methods=['POST'])
def return_request():
    customer_email = request.form.get('customer_email')
    line_item_names = request.form.getlist('line_item_name[]')
    line_item_ids = request.form.getlist('line_item_id[]')  # New field for line item IDs
    order_ids = request.form.getlist('order_id[]')  # New field for order IDs
    quantities = request.form.getlist('quantity[]')
    reasons = request.form.getlist('reason[]')
    tracking_number = request.form.get('tracking_number')
    shipping_carrier = request.form.get('shipping_carrier')

    return_requests = []  # Collect all return requests for the email

    # Loop through each line item and save to the database
    for line_item_name, line_item_id, order_id, quantity, reason in zip(line_item_names, line_item_ids, order_ids, quantities, reasons):
        return_request = ReturnRequest(
            customer_email=customer_email,
            line_item_name=line_item_name,
            line_item_id=line_item_id,  # Store line item ID
            order_id=order_id,  # Store order ID
            quantity=int(quantity),  # Convert to int
            reason=reason,
            tracking_number=tracking_number,
            shipping_carrier=shipping_carrier
        )
        db.session.add(return_request)
        return_requests.append(return_request)  # Add to the list for email

    db.session.commit()  # Commit the transaction

    # Render the invoice template
    rendered_html = render_template(
        'email/return_request_invoice.html',  # Path to the template
        return_requests=return_requests,
        tracking_number=tracking_number,
        shipping_carrier=shipping_carrier
    )

    # Send email to customer with detailed return request information
    msg = Message('Return Request Submitted', recipients=[customer_email])
    msg.html = rendered_html  # Send as HTML
    mail.send(msg)  # Send customer email

    # Admin receives an email with the same details
    admin_email = Config.MAIL_DEFAULT_SENDER  # Replace with your admin email
    msg_admin = Message('New Return Request Submitted', recipients=[admin_email])
    msg_admin.html = rendered_html  # Send as HTML to admin
    mail.send(msg_admin)  # Send admin email

    # Redirect with success message
    message = 'Return request successfully submitted!'
    return redirect(f"https://{Config.SHOP_NAME}/pages/return-form-page/?message={quote(message)}")  # Redirect after submission


# Admin view return requests
@return_request_bp.route('/view-return-requests', methods=['GET'])
def view_return_requests():
    # Get search term and date range from query parameters
    search_query = request.args.get('search', '').strip()
    from_date = request.args.get('from_date', '').strip()
    to_date = request.args.get('to_date', '').strip()

    # Pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = 10

    # Base query for ReturnRequest
    query = ReturnRequest.query.order_by(ReturnRequest.created_at.desc())

    # Apply search filter across multiple columns if search query is provided
    if search_query:
        query = query.filter(or_(
            ReturnRequest.order_id.ilike(f'%{search_query}%'),
            ReturnRequest.line_item_id.ilike(f'%{search_query}%'),
            ReturnRequest.customer_email.ilike(f'%{search_query}%'),
            ReturnRequest.tracking_number.ilike(f'%{search_query}%'),
            ReturnRequest.shipping_carrier.ilike(f'%{search_query}%')
        ))

    # Apply date range filter if both from_date and to_date are provided
    if from_date and to_date:
        try:
            # Convert string dates to datetime objects
            from_date_obj = datetime.strptime(from_date, '%Y-%m-%d')
            to_date_obj = datetime.strptime(to_date, '%Y-%m-%d')

            # Filter based on the created_at column
            query = query.filter(ReturnRequest.created_at.between(from_date_obj, to_date_obj))
        except ValueError:
            # Handle invalid date format error (optional: flash a message to the user)
            print("Invalid date format. Please use YYYY-MM-DD.")
    
    # Paginate the filtered or unfiltered query (Fixed pagination method)
    paginated_return_requests = query.paginate(page=page, per_page=per_page, error_out=False)

    # Get shop details
    shop = shopify.Shop.current()
    shop_currency = shop.currency

    # Fetch product images and prices from Shopify
    product_details = {}

    # Set up Shopify API connection
    shopify.ShopifyResource.set_site(f"https://{Config.SHOP_NAME}/admin/api/{Config.API_VERSION}")
    shopify.ShopifyResource.set_user(Config.SHOPIFY_API_KEY)
    shopify.ShopifyResource.set_password(Config.ACCESS_TOKEN)

    # Iterate through paginated return requests to fetch product details
    for return_request in paginated_return_requests.items:
        try:
            # Fetch the order from Shopify API
            shopify_order = shopify.Order.find(return_request.order_id)

            # Fetch line item data
            product_id = return_request.line_item_id

            if shopify_order.line_items:
                for line_item in shopify_order.line_items:
                    if line_item.id == int(product_id):
                        product_details[product_id] = {
                            'price': line_item.price,
                        }
                        break  # Exit loop once the matching line item is found

        except Exception as e:
            print(f"Error fetching product details for order_id {return_request.order_id}: {e}")

    # Prepare pagination details
    total_pages = paginated_return_requests.pages
    total_requests = paginated_return_requests.total

    # Check if there are no results found
    no_results = len(paginated_return_requests.items) == 0

    # Render the template with return requests, product details, and pagination
    return render_template(
        'view-return-requests.html', 
        return_requests=paginated_return_requests.items, 
        product_details=product_details, 
        shop_currency=shop_currency, 
        page=page, 
        total_pages=total_pages, 
        total_requests=total_requests, 
        search_query=search_query,  # Pass search query to the template
        from_date=from_date,        # Pass from_date to the template
        to_date=to_date,            # Pass to_date to the template
        no_results=no_results      # Pass no_results to the template
    )