"""Fixtures isolées : aucune connexion à la base PostgreSQL du projet."""

import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# database.py exige ces variables à l'import. Les valeurs locales sont restaurées
# immédiatement après ; cet engine PostgreSQL n'ouvre aucune connexion.
with patch.dict(os.environ, {
    "POSTGRES_USER": "api_test",
    "POSTGRES_PASSWORD": "api_test",
    "POSTGRES_DB": "api_test",
    "POSTGRES_HOST": "invalid.test",
    "POSTGRES_PORT": "5432",
}):
    from app.database import Base
    from app.dependencies import get_db
    from app import main


@pytest.fixture
def db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(db_engine, monkeypatch):
    sessions = sessionmaker(bind=db_engine, autoflush=False)

    def override_get_db():
        with sessions() as session:
            yield session

    previous_overrides = main.app.dependency_overrides.copy()
    main.app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(main, "engine", db_engine)
    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
        main.app.dependency_overrides.update(previous_overrides)


@pytest.fixture
def related_ids(client):
    """Crée les parents via l'API pour les ressources avec clés étrangères."""
    def create(resource, payload, key):
        response = client.post(f"/api/{resource}/", json=payload)
        assert response.status_code == 201, response.text
        return response.json()[key]

    robot = create("robots", {
        "nom_robot": "Robot parent", "modele": "V1",
        "statut_robot": "disponible", "date_mise_service": "2026-01-01",
    }, "id_robot")
    parcelle = create("parcelles", {
        "nom_parcelle": "Parcelle parent", "surface_m2": "100.50",
        "culture": "ble",
    }, "id_parcelle")
    trajet = create("trajets", {"nom_trajet": "Trajet parent"}, "id_trajet")
    mission = create("missions", {
        "type_mission": "inspection", "date_debut": "2026-01-01T10:00:00",
        "statut_mission": "en_cours", "id_robot": robot,
        "id_parcelle": parcelle, "id_trajet": trajet,
    }, "id_mission")
    detection = create("detections", {
        "date_detection": "2026-01-01T10:01:00", "classe_detectee": "plante",
        "confiance": "0.9500", "x_centre": 10.0, "y_centre": 20.0,
        "largeur": 5.0, "hauteur": 8.0, "id_mission": mission,
    }, "id_detection")
    return {"id_robot": robot, "id_parcelle": parcelle, "id_trajet": trajet,
            "id_mission": mission, "id_detection": detection}
