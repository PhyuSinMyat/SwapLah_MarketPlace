"""Database models for SwapLah."""
import uuid
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

CATEGORIES = [
    "Books", "Textbooks", "Lab Equipment", "Electronics",
    "Stationery", "Clothing", "Others"
]
CONDITIONS = ["New", "Like New", "Good", "Fair"]
REPORT_REASONS = [
    "Spam", "Inappropriate Content",
    "Counterfeit Item", "Prohibited Item", "Other"
]


def generate_uuid():
    """Generate a new UUID string."""
    return str(uuid.uuid4())


def _now():
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


class User(db.Model):
    """User model for buyers and sellers."""

    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    display_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=_now)

    listings = db.relationship(
        "Listing", backref="seller", lazy=True,
        foreign_keys="Listing.seller_id"
    )

    def set_password(self, password):
        """Hash and store the password."""
        from app.utils.security import hash_password
        self.password_hash = hash_password(password)

    def check_password(self, password):
        """Verify a password against the stored hash."""
        from app.utils.security import verify_password
        return verify_password(self.password_hash, password)

    def to_dict(self):
        """Return user as dictionary (no password)."""
        return {
            "id": self.id,
            "student_id": self.student_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "display_name": self.display_name,
            "email": self.email,
            "contact_number": self.contact_number,
            "is_active": self.is_active,
        }


class Listing(db.Model):
    """Listing model for items being sold or swapped."""

    __tablename__ = "listings"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    condition = db.Column(db.String(20), nullable=False)
    image_url = db.Column(db.String(500), nullable=True)
    seller_id = db.Column(
        db.String(36), db.ForeignKey("users.id"), nullable=False
    )
    listing_date = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)
    is_deleted = db.Column(db.Boolean, default=False, nullable=False)

    # explicit foreign_keys to resolve ambiguity with swap_listing_id
    offers = db.relationship(
        "Offer", backref="listing", lazy=True,
        foreign_keys="Offer.listing_id"
    )
    reports = db.relationship("Report", backref="listing", lazy=True)

    def to_dict(self):
        """Return listing as dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "price": self.price,
            "category": self.category,
            "condition": self.condition,
            "image_url": self.image_url,
            "seller_id": self.seller_id,
            "seller_display_name": (
                self.seller.display_name if self.seller else None
            ),
            "seller_email": self.seller.email if self.seller else None,
            "seller_contact": (
                self.seller.contact_number if self.seller else None
            ),
            "listing_date": (
                self.listing_date.isoformat() if self.listing_date else None
            ),
            "updated_at": (
                self.updated_at.isoformat() if self.updated_at else None
            ),
            "is_deleted": self.is_deleted,
        }


class Offer(db.Model):
    """Offer model for buyer proposals."""

    __tablename__ = "offers"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    listing_id = db.Column(
        db.String(36), db.ForeignKey("listings.id"), nullable=False
    )
    buyer_id = db.Column(
        db.String(36), db.ForeignKey("users.id"), nullable=False
    )
    offer_type = db.Column(db.String(10), nullable=False)  # 'price' or 'swap'
    proposed_price = db.Column(db.String(50), nullable=True)
    swap_listing_id = db.Column(
        db.String(36), db.ForeignKey("listings.id"), nullable=True
    )
    status = db.Column(db.String(20), default="pending", nullable=False)
    created_at = db.Column(db.DateTime, default=_now)
    updated_at = db.Column(db.DateTime, default=_now, onupdate=_now)

    buyer = db.relationship("User", foreign_keys=[buyer_id])
    swap_listing = db.relationship("Listing", foreign_keys=[swap_listing_id])

    def to_dict(self):
        """Return offer as dictionary."""
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "buyer_id": self.buyer_id,
            "offer_type": self.offer_type,
            "proposed_price": self.proposed_price,
            "swap_listing_id": self.swap_listing_id,
            "status": self.status,
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }


class Review(db.Model):
    """Review model for post-transaction ratings."""

    __tablename__ = "reviews"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    offer_id = db.Column(
        db.String(36), db.ForeignKey("offers.id"), nullable=False
    )
    reviewer_id = db.Column(
        db.String(36), db.ForeignKey("users.id"), nullable=False
    )
    reviewee_id = db.Column(
        db.String(36), db.ForeignKey("users.id"), nullable=False
    )
    star_rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_now)

    offer = db.relationship("Offer", backref="reviews")
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])
    reviewee = db.relationship("User", foreign_keys=[reviewee_id])

    def to_dict(self):
        """Return review as dictionary."""
        return {
            "id": self.id,
            "offer_id": self.offer_id,
            "reviewer_id": self.reviewer_id,
            "reviewee_id": self.reviewee_id,
            "star_rating": self.star_rating,
            "comment": self.comment,
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }


class Report(db.Model):
    """Report model for flagging inappropriate listings."""

    __tablename__ = "reports"

    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    listing_id = db.Column(
        db.String(36), db.ForeignKey("listings.id"), nullable=False
    )
    reporter_id = db.Column(
        db.String(36), db.ForeignKey("users.id"), nullable=False
    )
    reason = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)
    created_at = db.Column(db.DateTime, default=_now)

    reporter = db.relationship("User", foreign_keys=[reporter_id])

    def to_dict(self):
        """Return report as dictionary."""
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "reporter_id": self.reporter_id,
            "reason": self.reason,
            "description": self.description,
            "status": self.status,
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }
