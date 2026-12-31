"""Conflits SQL et récupération après rollback."""

import pytest

from .test_resources import CASES, FOREIGN_KEYS, create


@pytest.mark.parametrize("surface", ["0", "-1"])
def test_invalid_surface_does_not_persist(client, surface):
    payload = {"nom_parcelle": "Test", "surface_m2": surface, "culture": "ble"}
    response = client.post("/api/parcelles/", json=payload)
    assert response.status_code == 409
    assert client.get("/api/parcelles/").json() == []
    create(client, "/api/parcelles/", {**payload, "surface_m2": "1.50"})


def test_failed_update_preserves_previous_values(client):
    row = create(client, "/api/parcelles/", {
        "nom_parcelle": "Test", "surface_m2": "10.00", "culture": "ble",
    })
    url = f"/api/parcelles/{row['id_parcelle']}"
    response = client.put(url, json={"surface_m2": "-1", "culture": "mais"})
    assert response.status_code == 409
    assert client.get(url).json() == row
    assert client.put(url, json={"surface_m2": "20.00"}).status_code == 200


@pytest.mark.parametrize("name", list(FOREIGN_KEYS))
def test_foreign_key_conflict(client, related_ids, name):
    case = next(case for case in CASES if case[0] == name)
    payload = dict(case[3])
    payload.update({field: related_ids[field] for field in FOREIGN_KEYS[name]})
    field = FOREIGN_KEYS[name][0]
    payload[field] = 999999
    url = f"/api/{name}/"
    before = client.get(url).json()
    response = client.post(url, json=payload)
    assert response.status_code == 409
    assert client.get(url).json() == before
    payload[field] = related_ids[field]
    create(client, url, payload)


@pytest.mark.parametrize("changes", [
    {"confiance": "-0.01"}, {"confiance": "1.01"},
    {"largeur": 0}, {"hauteur": -1},
])
def test_detection_constraints(client, related_ids, changes):
    payload = dict(next(case[3] for case in CASES if case[0] == "detections"))
    payload.update(id_mission=related_ids["id_mission"])
    before = client.get("/api/detections/").json()
    response = client.post("/api/detections/", json={**payload, **changes})
    assert response.status_code == 409
    assert client.get("/api/detections/").json() == before


def test_mission_end_cannot_precede_start(client, related_ids):
    payload = dict(next(case[3] for case in CASES if case[0] == "missions"))
    payload.update(id_robot=related_ids["id_robot"], id_parcelle=related_ids["id_parcelle"])
    response = client.post("/api/missions/", json={
        **payload, "date_fin": "2026-01-31T10:00:00",
    })
    assert response.status_code == 409
    create(client, "/api/missions/", {**payload, "date_fin": "2026-02-01T11:00:00"})


def test_delete_referenced_robot_returns_conflict(client, related_ids):
    url = f"/api/robots/{related_ids['id_robot']}"
    before = client.get(url).json()
    response = client.delete(url)
    assert response.status_code == 409
    assert client.get(url).json() == before
    assert client.get(f"/api/missions/{related_ids['id_mission']}").status_code == 200


def test_null_required_column_returns_conflict(client):
    row = create(client, "/api/trajets/", {"nom_trajet": "Test"})
    url = f"/api/trajets/{row['id_trajet']}"
    assert client.put(url, json={"nom_trajet": None}).status_code == 409
    assert client.get(url).json() == row
