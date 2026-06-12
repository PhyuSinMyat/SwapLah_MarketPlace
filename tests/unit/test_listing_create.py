"""API tests — POST /api/listings — US-06 Create Listing.

TC IDs map to AC1–AC5. Test isolation: each test uses its own in-memory DB.
"""
from tests.conftest import seed_user

VALID = {
    'title': 'Python Textbook',
    'description': 'Good condition',
    'price': '15.00',
    'category': 'Textbooks',
    'condition': 'Good',
    'image': 'test.jpg',
}


def _seed_seller(app, user_id=1):
    with app.app_context():
        from app.db import get_db
        seed_user(get_db(), user_id, 'Seller')


# TC-LIST-001 — AC1: valid create → 201 + listing id
def test_tc_list_001_valid_create_returns_201(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=VALID)
    assert resp.status_code == 201
    body = resp.get_json()
    assert 'id' in body

    with app.app_context():
        from app.db import get_db
        row = get_db().execute(
            'SELECT title, seller_id FROM listings WHERE id = ?',
            (body['id'],),
        ).fetchone()
    assert row['title'] == 'Python Textbook'
    assert row['seller_id'] == 1


# TC-LIST-002..005, 015 — AC2: missing required fields → 400
def test_tc_list_002_missing_title_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, title=''))
    assert resp.status_code == 400


def test_tc_list_003_missing_description_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, description=''))
    assert resp.status_code == 400


def test_tc_list_004_missing_price_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, price=''))
    assert resp.status_code == 400


def test_tc_list_005_missing_image_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, image=''))
    assert resp.status_code == 400


def test_tc_list_015_missing_category_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, category=''))
    assert resp.status_code == 400


# TC-LIST-006 — AC3: invalid category → 400 stating valid categories
def test_tc_list_006_invalid_category_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, category='Invalid'))
    assert resp.status_code == 400
    assert 'Textbooks' in resp.get_json()['error']


# TC-LIST-007 — AC4: invalid condition → 400
def test_tc_list_007_invalid_condition_rejected(auth_client, app):
    _seed_seller(app)
    resp = auth_client.post('/api/listings', json=dict(VALID, condition='Broken'))
    assert resp.status_code == 400


# TC-LIST-008 — AC5: unauthenticated → 401, no listing created
def test_tc_list_008_unauthenticated_returns_401(client, app):
    resp = client.post('/api/listings', json=VALID)
    assert resp.status_code == 401
    assert resp.data == b''
    with app.app_context():
        from app.db import get_db
        count = get_db().execute('SELECT COUNT(*) AS n FROM listings').fetchone()['n']
    assert count == 0