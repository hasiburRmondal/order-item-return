from flask_sqlalchemy import SQLAlchemy
import uuid

db = SQLAlchemy()

from .ShopifyOwner import ShopifyOwner, RoleEnum
from .ReturnRequest import ReturnRequest
