# order_service.py
from setup_shopify_session import shopify_api_session
import shopify

def get_line_item_images(order_id):
    shopify_api_session()

    try:
        # Fetch the order by its ID
        order = shopify.Order.find(order_id)

        # Prepare a list to hold image URLs
        images = []

        # Loop through the line items to collect product image URLs
        for item in order.line_items:
            product_id = item.product_id  # Get the product ID from the line item

            # Fetch the product by its ID
            product = shopify.Product.find(product_id)

            # Check if the product has images
            if product and product.images:
                # Add each product image URL to the list
                for product_image in product.images:
                    images.append(product_image.src)
                    # Debug: Print each image URL
                    # print(f"Image for Product {product_id}: {product_image.src}")
            else:
                print(f"No images found for Product ID: {product_id}")

        return {'order_id': order_id, 'images': images}

    except Exception as e:
        # Return the error message in case of an exception
        return {'error': str(e)}