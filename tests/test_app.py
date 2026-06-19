from parenting_ai.app import create_app


def test_home_endpoint():
    app = create_app()
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["service"] == "Parenting AI Assistant"


def test_frontend_route():
    app = create_app()
    client = app.test_client()
    response = client.get("/app")
    assert response.status_code == 200
    assert b"Parenting Platform" in response.data