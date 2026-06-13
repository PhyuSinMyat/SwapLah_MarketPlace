"""Core/system routes that are not tied to any feature epic.

Provides the assignment-required GET /api/health endpoint. This is foundational
scaffolding owned by the repo, not by a single user story — keep /api/health
stable because the CI pipeline uses it as a server smoke-check before UI tests.
"""
from flask import Blueprint, jsonify

core_bp = Blueprint('core', __name__)


@core_bp.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint. Returns {"status": "ok"} per the assignment API spec."""
    return jsonify({'status': 'ok'}), 200
