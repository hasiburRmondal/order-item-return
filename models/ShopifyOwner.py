from . import db
import uuid
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from enum import Enum


class RoleEnum(Enum):
    ADMIN = 'administrator'
    USER = 'user'


class ShopifyOwner(db.Model, UserMixin):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # Store hashed password
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    role = db.Column(db.Enum(RoleEnum), nullable=False, default=RoleEnum.USER.value)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def __repr__(self):
        return f"<ShopifyOwner {self.email}>"
