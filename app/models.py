"""SwapLah database models."""

import datetime

from werkzeug.security import generate_password_hash

from app import db


class User(db.Model):
    """Represents a registered SwapLah user."""

    def set_password(self, password):
        """Hash and store the user's password."""
        ...

    def check_password(self, password):
        """Verify the user's password against the stored hash."""
        ...


class Listing(db.Model):
    """Represents an item listing on SwapLah."""