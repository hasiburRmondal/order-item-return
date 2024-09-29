import requests

class Config:
    # ==========Shopify API credentials===========================

    SHOPIFY_API_KEY = 'abdb93df284bea055fd0091ffcc80ff7'
    ACCESS_TOKEN = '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'
    SHOP_NAME = 'tprintcopy.myshopify.com'  # without .myshopify.com
    API_VERSION = '2024-01'  # Update this as needed

    # Variable to cache the latest API version
    latest_api_version = None

    # Function to dynamically fetch the latest Shopify API version
    @classmethod
    def get_latest_api_version(cls):
        if cls.latest_api_version:
            return cls.latest_api_version

        version_url = f"https://{cls.SHOP_NAME}/admin/api/unstable/versions.json"
        
        headers = {
            "X-Shopify-Access-Token": cls.ACCESS_TOKEN,
            "Content-Type": "application/json"
        }
        
        response = requests.get(version_url, headers=headers)
        
        if response.status_code == 200:
            versions = response.json().get("versions", [])
            # Filter stable versions only
            stable_versions = [v for v in versions if v["display_name"] == "stable"]
            if stable_versions:
                cls.latest_api_version = stable_versions[0]['handle']
                return cls.latest_api_version
        # Fallback to the pre-defined version if the API request fails
        return cls.API_VERSION

    # ==========Flask-Mail configuration
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587  # TLS port
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'hasibur959@gmail.com'  # Your Gmail address
    MAIL_PASSWORD = 'antl wiaf rmfq tybn'  # Your Gmail password or app password
    MAIL_DEFAULT_SENDER = 'hasibur959@gmail.com'  # Your Gmail address
