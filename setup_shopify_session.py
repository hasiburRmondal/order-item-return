import shopify
from config import Config

# Setup the Shopify API session
def shopify_api_session():
    shop_url = f"https://{Config.SHOPIFY_API_KEY}:{Config.ACCESS_TOKEN}@{Config.SHOP_NAME}/admin"
    shopify.ShopifyResource.set_site(shop_url)
