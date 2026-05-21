def test_create_listing(client):
    response = client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Year 1 IT notes",
        "price": "Free",
        "category": "Books",
        "condition": "Like New",
        "image_url": "http://example.com/book.jpg"
    })
    assert response.status_code == 201
    assert response.json["title"] == "Python Textbook"
