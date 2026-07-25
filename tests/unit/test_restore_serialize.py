"""Unit test for _serialize_removed in app/admin/restore.py.

Already a pure function (dict-like row in, plain dict out) but had no
direct unit test before — only exercised indirectly via API tests.
"""

from app.admin.restore import _serialize_removed


def test_serialize_removed_shape_and_values():
    row = {
        'id': 3, 'title': 'Desk Lamp', 'description': 'LED lamp',
        'price': 20.0, 'price_type': 'fixed', 'category': 'Furniture',
        'condition': 'Good', 'image': 'lamp.jpg', 'status': 'deleted',
        'seller_name': 'Seller One', 'updated_at': '2026-07-02 00:00:00',
    }
    out = _serialize_removed(row)
    assert out['title'] == 'Desk Lamp'
    assert out['seller_name'] == 'Seller One'
    assert out['removed_at'] == '2026-07-02 00:00:00'
    assert set(out) == {
        'id', 'title', 'description', 'price', 'price_type', 'category',
        'condition', 'image', 'status', 'seller_name', 'removed_at',
    }
