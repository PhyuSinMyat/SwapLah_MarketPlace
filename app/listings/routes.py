"""Route handlers for the Listings epic.

US-06  POST /api/listings              — create a listing
US-07  PUT  /api/listings/<listing_id> — edit a listing you own

Auth pattern matches the rest of the app (see app/reviews/routes.py):
  API endpoints → 401 with an empty body when unauthenticated.

A create request may arrive as JSON (with an `image` reference string) or as
multipart/form-data (with an uploaded image file), so the same endpoint serves
both the browser form and API/test clients.
"""
import os

from flask import (
    request, jsonify, session, current_app, render_template,
    redirect, send_from_directory, abort,
)
from werkzeug.utils import secure_filename

from app.db import get_db
from . import listings_bp
from .validators import (
    validate_create,
    validate_edit,
    normalize_price,
    validate_category,
    validate_condition,
    validate_sort,
    EDITABLE_FIELDS,
    SORT_CLAUSES,
    DEFAULT_SORT,
    VALID_CATEGORIES,
    VALID_CONDITIONS,
)


# ---------------------------------------------------------------------------
# Auth helpers — mirror app/reviews/routes.py so behaviour is consistent
# ---------------------------------------------------------------------------

def _current_user_id():
    """Return the logged-in user's id, or None."""
    return session.get('user_id')


def _api_auth_required():
    """Return an empty 401 response if not logged in, else None."""
    if not _current_user_id():
        return '', 401
    return None


# ---------------------------------------------------------------------------
# Payload extraction (JSON or multipart form)
# ---------------------------------------------------------------------------

def _save_uploaded_image():
    """Persist an uploaded image to UPLOAD_FOLDER, returning its filename.

    Returns None when no usable file part is present.
    """
    file = request.files.get('image')
    if not file or not file.filename:
        return None
    filename = secure_filename(file.filename)
    upload_dir = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)
    file.save(os.path.join(upload_dir, filename))
    return filename


def _extract_payload():
    """Return (data_dict, image_ref) from either a multipart form or JSON body."""
    content_type = request.content_type or ''
    if 'multipart/form-data' in content_type:
        data = {key: request.form.get(key) for key in request.form}
        image_ref = _save_uploaded_image() or request.form.get('image')
        return data, image_ref
    data = request.get_json(silent=True) or {}
    return dict(data), data.get('image')


def _clean(value):
    """Trim surrounding whitespace from string values; pass others through."""
    return value.strip() if isinstance(value, str) else value


def _build_listing_payload(row):
    """Convert a listings row into the public API response shape."""
    return {
        'id': row['id'],
        'seller_id': row['seller_id'],
        'title': row['title'],
        'description': row['description'],
        'price': row['price'],
        'category': row['category'],
        'condition': row['condition'],
        'image': row['image'],
        'created_at': row['created_at'],
        'updated_at': row['updated_at'],
    }


# ---------------------------------------------------------------------------
# Page routes (server-rendered frontend for the Listings epic)
#
# Page auth uses the same session cookie as the JSON API above (matching the
# pattern the rest of the app relies on — see app/auth/routes.py). Pages that
# require a login redirect to '/login' when signed out.
# ---------------------------------------------------------------------------

@listings_bp.route('/listings', methods=['GET'])
def browse_page():
    """Server-rendered marketplace page (US-16/US-17/US-26/US-27). All data is
    loaded client-side from GET /api/listings, so sort (US-27) and delete
    (US-26) reuse the same API the tests exercise. current_user_id lets the page
    show Edit/Delete buttons only on the viewer's own listings (the API still
    enforces ownership)."""
    return render_template(
        'listings/browse.html',
        current_user_id=_current_user_id(),
    )


@listings_bp.route('/listings/new', methods=['GET'])
def create_page():
    """US-06: create-listing form. The form POSTs multipart/form-data (so it can
    carry an uploaded image) to POST /api/listings via JS."""
    if not _current_user_id():
        return redirect('/login')
    return render_template(
        'listings/create.html',
        categories=VALID_CATEGORIES,
        conditions=VALID_CONDITIONS,
        protected=True,
    )


@listings_bp.route('/listings/<int:listing_id>/edit', methods=['GET'])
def edit_page(listing_id):
    """US-07: edit-listing form, pre-filled from the listing's current values.

    Ownership is checked here so a non-owner never even sees the form; the PUT
    API still re-checks ownership (403) as the real guard.
    """
    user_id = _current_user_id()
    if not user_id:
        return redirect('/login')

    db = get_db()
    row = db.execute(
        'SELECT id, seller_id, title, description, price, category, condition, '
        'image, status, created_at, updated_at FROM listings WHERE id = ?',
        (listing_id,),
    ).fetchone()

    if not row or row['status'] != 'active':
        abort(404)
    if row['seller_id'] != user_id:
        abort(403)

    return render_template(
        'listings/edit.html',
        listing=_build_listing_payload(row),
        categories=VALID_CATEGORIES,
        conditions=VALID_CONDITIONS,
        protected=True,
    )


@listings_bp.route('/uploads/<path:filename>', methods=['GET'])
def uploaded_image(filename):
    """Serve an image a seller uploaded when creating a listing (US-06/AC1).

    Files live in UPLOAD_FOLDER (outside Flask's static dir), so they need an
    explicit route. send_from_directory guards against path traversal.
    """
    upload_dir = os.path.abspath(current_app.config['UPLOAD_FOLDER'])
    return send_from_directory(upload_dir, filename)


# ---------------------------------------------------------------------------
# US-16 + US-17 + US-27  GET /api/listings
# ---------------------------------------------------------------------------

def _build_list_query(category, condition, search_term, sort):
    """Build the (query, params) pair for a filtered/sorted listings read.

    The ORDER BY clause is looked up from SORT_CLAUSES by key, so the caller's
    raw sort value never touches the SQL string — only whitelisted clauses do.

    Soft-deleted listings (US-36: is_deleted = 1) are excluded from every public
    read so buyers never see them (US-36 AC2). Category and condition are
    independent filters (US-37) — either, both, or neither may be applied.
    """
    query = (
        'SELECT id, seller_id, title, description, price, category, condition, '
        'image, created_at, updated_at '
        'FROM listings '
        "WHERE status = 'active' AND is_deleted = 0"
    )
    params = []

    if category:
        query += ' AND category = ?'
        params.append(category)

    if condition:
        query += ' AND condition = ?'
        params.append(condition)

    if search_term:
        query += ' AND (LOWER(title) LIKE ? OR LOWER(description) LIKE ?)'
        like_term = f'%{search_term.lower()}%'
        params.extend([like_term, like_term])

    query += ' ORDER BY ' + SORT_CLAUSES[sort or DEFAULT_SORT]
    return query, params


@listings_bp.route('/api/listings', methods=['GET'])
def list_listings():
    """US-16/US-17 search+filter, US-27 sort, US-37 condition filter (public)."""
    search_term = (request.args.get('search') or '').strip()
    category = (request.args.get('category') or '').strip()
    condition = (request.args.get('condition') or '').strip()
    sort = (request.args.get('sort') or '').strip()

    if category:
        err = validate_category(category)
        if err:
            return jsonify({'error': err}), 400

    if condition:
        err = validate_condition(condition)
        if err:
            return jsonify({'error': err}), 400

    err = validate_sort(sort)
    if err:
        return jsonify({'error': err}), 400

    query, params = _build_list_query(category, condition, search_term, sort)
    rows = get_db().execute(query, params).fetchall()
    return jsonify([_build_listing_payload(row) for row in rows]), 200


# ---------------------------------------------------------------------------
# US-06  POST /api/listings
# ---------------------------------------------------------------------------

@listings_bp.route('/api/listings', methods=['POST'])
def create_listing():
    """US-06: create a listing. Returns 201 with the new listing id."""
    guard = _api_auth_required()
    if guard:
        return guard

    data, image_ref = _extract_payload()

    err = validate_create(data, has_image=bool(image_ref))
    if err:
        return jsonify({'error': err}), 400

    price, _ = normalize_price(data.get('price'))
    db = get_db()
    cursor = db.execute(
        'INSERT INTO listings '
        '(seller_id, title, description, price, category, condition, image) '
        'VALUES (?, ?, ?, ?, ?, ?, ?)',
        (
            _current_user_id(),
            _clean(data['title']),
            _clean(data['description']),
            price,
            _clean(data['category']),
            _clean(data['condition']),
            _clean(image_ref),
        ),
    )
    db.commit()
    return jsonify({'id': cursor.lastrowid, 'message': 'Listing created'}), 201


# ---------------------------------------------------------------------------
# US-07  PUT /api/listings/<listing_id>
# ---------------------------------------------------------------------------

def _apply_updates(db, listing_id, data):
    """Update only the supplied editable fields and bump updated_at (AC2).

    Column names come exclusively from the EDITABLE_FIELDS whitelist, never
    from user input, so building the SET clause this way stays injection-safe;
    all values remain parameterized.
    """
    assignments, params = [], []
    for field in (f for f in EDITABLE_FIELDS if f in data):
        value = normalize_price(data[field])[0] if field == 'price' else _clean(data[field])
        assignments.append(f'{field} = ?')
        params.append(value)

    assignments.append('updated_at = CURRENT_TIMESTAMP')
    params.append(listing_id)
    db.execute(f'UPDATE listings SET {", ".join(assignments)} WHERE id = ?', params)


@listings_bp.route('/api/listings/<int:listing_id>', methods=['PUT'])
def edit_listing(listing_id):
    """US-07: edit a listing you own. Returns 200 on success."""
    guard = _api_auth_required()
    if guard:
        return guard

    db = get_db()
    listing = db.execute(
        'SELECT id, seller_id FROM listings WHERE id = ?', (listing_id,)
    ).fetchone()
    if not listing:
        return jsonify({'error': 'Listing not found'}), 404
    if listing['seller_id'] != _current_user_id():
        return jsonify({'error': 'You do not own this listing'}), 403

    data = request.get_json(silent=True) or {}
    err = validate_edit(data)
    if err:
        return jsonify({'error': err}), 400

    _apply_updates(db, listing_id, data)
    db.commit()
    return jsonify({'message': 'Listing updated'}), 200


# ---------------------------------------------------------------------------
# US-26  DELETE /api/listings/<listing_id>
# ---------------------------------------------------------------------------

@listings_bp.route('/api/listings/<int:listing_id>', methods=['DELETE'])
def delete_listing(listing_id):
    """US-26 / US-36: soft-delete a listing you own. Returns 200 on success.

    Soft delete flags the row is_deleted=1 (US-36 AC1) rather than removing it,
    so every original column value is preserved for transaction history
    (US-36 AC4) and admin oversight (US-36 AC5). The listing drops out of every
    public read (list_listings filters is_deleted=0) so buyers no longer see it
    (US-36 AC2). status is also set to 'deleted' to keep the US-26 contract.

    A duplicate delete is prevented: an already-deleted listing is treated as
    gone → 404, so the second request is a no-op (US-36 AC3 / US-26 AC4).
    """
    guard = _api_auth_required()
    if guard:
        return guard

    db = get_db()
    listing = db.execute(
        'SELECT id, seller_id, status, is_deleted FROM listings WHERE id = ?',
        (listing_id,),
    ).fetchone()
    # Already soft-deleted (via is_deleted flag or legacy status) → treat as gone.
    if not listing or listing['is_deleted'] or listing['status'] == 'deleted':
        return jsonify({'error': 'Listing not found'}), 404
    if listing['seller_id'] != _current_user_id():
        return jsonify({'error': 'You do not own this listing'}), 403

    db.execute(
        "UPDATE listings SET is_deleted = 1, status = 'deleted', "
        'updated_at = CURRENT_TIMESTAMP WHERE id = ?',
        (listing_id,),
    )
    db.commit()
    return jsonify({'message': 'Listing deleted'}), 200
