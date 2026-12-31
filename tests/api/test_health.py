from unittest.mock import MagicMock, Mock

from app import main


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Robot Agricole API", "status": "running"}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_database_health(client):
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}


def test_database_unavailable(client, monkeypatch):
    engine = Mock()
    engine.connect.side_effect = RuntimeError("Database unavailable")
    monkeypatch.setattr(main, "engine", engine)
    response = client.get("/health/db")
    # Contrat actuel : l'état dégradé est dans le JSON, avec un statut HTTP 200.
    assert response.status_code == 200
    assert response.json() == {
        "status": "unhealthy", "database": "disconnected",
        "error": "Database unavailable",
    }


def test_database_query_failure(client, monkeypatch):
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.side_effect = RuntimeError("Query failed")
    monkeypatch.setattr(main, "engine", engine)
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json()["status"] == "unhealthy"
    assert response.json()["error"] == "Query failed"
    engine.connect.return_value.__exit__.assert_called_once()
