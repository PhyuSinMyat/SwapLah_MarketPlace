"""Offers and transactions routes for SwapLah.

POST /api/offers              — Submit a price or swap offer
GET  /api/offers/listing/<id> — View pending offers for a listing (seller only)
PUT  /api/offers/<id>/accept  — Accept an offer (seller only)
PUT  /api/offers/<id>/reject  — Reject an offer (seller only)
GET  /api/transactions        — View transaction history
"""

from flask import Blueprint

offers_bp = Blueprint("offers", __name__)

# Routes will be added in subsequent steps
