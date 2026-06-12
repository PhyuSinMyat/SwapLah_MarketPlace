"""API tests — PUT /api/listings/<id> — US-07 Edit Own Listing.

TC IDs map to AC1–AC5 plus field validation.
"""
from tests.conftest import seed_user, seed_listing

EDIT = {
    'title': 'Updated Python Textbook',
    'description': 'Still good',
    'price': '20.00',
    'category': 'Textbooks',
    'condition': 'Good',
    'image': 'test.jpg',
}


def _seed_owner_listing(app, listing_id=1, owner_id=1):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, owner_id, 'Seller')
        seed_listing(db, listing_id, seller_id=owner_id)


# TC-EDIT-001 — AC1: valid edit by owner → 200
def test_tc_edit_001_valid_edit_returns_200(auth_client, app):
    _seed_owner_listing(app)
    resp = auth_client.put('/api/listings/1', json=EDIT)
    assert resp.status_code == 200


# TC-EDIT-014 — AC1: DB reflects updated values
def test_tc_edit_014_db_reflects_updates(auth_client, app):
    _seed_owner_listing(app)
    auth_client.put('/api/listings/1', json=EDIT)
    with app.app_context():
        from app.db import get_db
        row = get_db().execute(
            'SELECT title, price FROM listings WHERE id = 1'
        ).fetchone()
    assert row['title'] == 'Updated Python Textbook'
    assert row['price'] == 20.0


# TC-EDIT-003 — AC2: updated_at is bumped after a successful edit
def test_tc_edit_003_updated_at_changes(auth_client, app):
    _seed_owner_listing(app)
    with app.app_context():
        from app.db import get_db
        before = get_db().execute(
            'SELECT updated_at FROM listings WHERE id = 1'
        ).fetchone()['updated_at']

    auth_client.put('/api/listings/1', json=EDIT)

    with app.app_context():
        from app.db import get_db
        after = get_db().execute(
            'SELECT updated_at FROM listings WHERE id = 1'
        ).fetchone()['updated_at']
    assert after > before


# TC-EDIT-007 — field validation: missing title → 400
def test_tc_edit_007_missing_title_rejected(auth_client, app):
    _seed_owner_listing(app)
    resp = auth_client.put('/api/listings/1', json=dict(EDIT, title=''))
    assert resp.status_code == 400


# TC-EDIT-008 — field validation: invalid category → 400
def test_tc_edit_008_invalid_category_rejected(auth_client, app):
    _seed_owner_listing(app)
    resp = auth_client.put('/api/listings/1', json=dict(EDIT, category='Invalid'))
    assert resp.status_code == 400
    assert 'Textbooks' in resp.get_json()['error']


# TC-EDIT-004 — AC3: User A cannot edit User B's listing → 403
def test_tc_edit_004_non_owner_forbidden(auth_client, app):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Alice')
        seed_user(db, 2, 'Bob')
        seed_listing(db, 1, seller_id=2, title="Bob's Item")
    # auth_client is logged in as user 1, listing 1 is owned by user 2
    resp = auth_client.put('/api/listings/1', json=EDIT)
    assert resp.status_code == 403


# TC-EDIT-015 — AC3: a forbidden edit leaves the listing unchanged
def test_tc_edit_015_forbidden_edit_no_change(auth_client, app):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Alice')
        seed_user(db, 2, 'Bob')
        seed_listing(db, 1, seller_id=2, title="Bob's Item")
    auth_client.put('/api/listings/1', json=EDIT)
    with app.app_context():
        from app.db import get_db
        row = get_db().execute('SELECT title FROM listings WHERE id = 1').fetchone()
    assert row['title'] == "Bob's Item"


# TC-EDIT-005 — AC4: non-existent listing → 404
def test_tc_edit_005_nonexistent_returns_404(auth_client, app):
    with app.app_context():
        from app.db import get_db
        seed_user(get_db(), 1, 'Alice')
    resp = auth_client.put('/api/listings/9999', json=EDIT)
    assert resp.status_code == 404


# TC-EDIT-006 — AC5: unauthenticated edit → 401
def test_tc_edit_006_unauthenticated_returns_401(client, app):
    _seed_owner_listing(app)
    resp = client.put('/api/listings/1', json=EDIT)
    assert resp.status_code == 401
    assert resp.data == b''