"""Contrats HTTP et persistance des dix ressources CRUD."""

from decimal import Decimal

import pytest


# resource, primary key, required field, payload, partial update
CASES = [
    ("robots", "id_robot", "nom_robot", {
        "nom_robot": "Robot test", "modele": "V2", "statut_robot": "pret",
        "date_mise_service": "2026-02-01",
    }, {"statut_robot": "maintenance"}),
    ("parcelles", "id_parcelle", "culture", {
        "nom_parcelle": "Champ test", "surface_m2": "25.50", "culture": "ble",
    }, {"culture": "mais"}),
    ("trajets", "id_trajet", "nom_trajet", {
        "nom_trajet": "Trajet test", "description_trajet": "Aller",
    }, {"description_trajet": "Retour"}),
    ("missions", "id_mission", "type_mission", {
        "type_mission": "inspection", "date_debut": "2026-02-01T10:00:00",
        "statut_mission": "en_cours",
    }, {"statut_mission": "terminee"}),
    ("navigations", "id_navigation", "direction", {
        "date_navigation": "2026-02-01T10:01:00", "ligne_detectee": True,
        "x_centre_image": 320.0, "vitesse_moteur_gauche": 0.1,
        "vitesse_moteur_droit": 0.2, "direction": "gauche",
    }, {"direction": "droite"}),
    ("detections", "id_detection", "classe_detectee", {
        "date_detection": "2026-02-01T10:02:00", "classe_detectee": "plante",
        "confiance": "0.9000", "x_centre": 12.0, "y_centre": 15.0,
        "largeur": 4.0, "hauteur": 6.0,
    }, {"classe_detectee": "adventice"}),
    ("actions", "id_action", "type_action", {
        "date_action": "2026-02-01T10:03:00", "type_action": "desherbage",
    }, {"resultat_action": "succes"}),
    ("maintenances", "id_maintenance", "type_maintenance", {
        "date_intervention": "2026-02-01T11:00:00", "type_maintenance": "revision",
    }, {"description_maintenance": "Controle termine"}),
    ("incidents", "id_incident", "code_erreur", {
        "date_incident": "2026-02-01T12:00:00", "code_erreur": "E01",
        "gravite": "faible",
    }, {"gravite": "forte"}),
    ("historique-missions", "id_evenement", "etat_mission", {
        "date_evenement": "2026-02-01T13:00:00", "etat_mission": "en_cours",
    }, {"etat_mission": "terminee"}),
]

FOREIGN_KEYS = {
    "missions": ("id_robot", "id_parcelle", "id_trajet"),
    "navigations": ("id_mission",),
    "detections": ("id_mission",),
    "actions": ("id_mission", "id_detection"),
    "maintenances": ("id_robot",),
    "incidents": ("id_robot", "id_mission"),
    "historique-missions": ("id_mission",),
}


@pytest.fixture(params=CASES, ids=[case[0] for case in CASES])
def resource(request, related_ids):
    name, key, required, payload, update = request.param
    payload = dict(payload)
    payload.update({field: related_ids[field] for field in FOREIGN_KEYS.get(name, ())})
    return f"/api/{name}/", key, required, payload, update


def create(client, url, payload):
    response = client.post(url, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_crud_lifecycle(client, resource):
    url, key, _, payload, update = resource
    before = client.get(url)
    assert before.status_code == 200
    assert isinstance(before.json(), list)

    created = create(client, url, payload)
    assert isinstance(created[key], int)
    for field, value in payload.items():
        if field in {"surface_m2", "confiance"}:
            assert Decimal(created[field]) == Decimal(value)
        else:
            assert created[field] == value

    item_url = f"{url}{created[key]}"
    fetched = client.get(item_url)
    assert fetched.status_code == 200
    assert fetched.json() == created
    listed = client.get(url)
    assert listed.status_code == 200
    assert len(listed.json()) == len(before.json()) + 1
    assert created in listed.json()

    response = client.put(item_url, json=update)
    assert response.status_code == 200, response.text
    expected = {**created, **update}
    assert response.json() == expected
    assert client.get(item_url).json() == expected

    response = client.delete(item_url)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(item_url).status_code == 404
    assert client.get(url).json() == before.json()


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_missing_resource(client, resource, method):
    url = resource[0] + "999999"
    kwargs = {"json": resource[4]} if method == "put" else {}
    response = getattr(client, method)(url, **kwargs)
    assert response.status_code == 404
    assert response.json() == {"detail": "Ressource introuvable."}


def test_required_field_is_validated(client, resource):
    url, _, required, payload, _ = resource
    del payload[required]
    response = client.post(url, json=payload)
    assert response.status_code == 422
    assert any(error["loc"] == [required] for error in response.json()["detail"])


@pytest.mark.parametrize("method", ["post", "put"])
def test_invalid_field_type(client, resource, method):
    url, key, required, payload, _ = resource
    before = client.get(url).json()
    if method == "put":
        created = create(client, url, payload)
        url += str(created[key])
    response = getattr(client, method)(url, json={**payload, required: []})
    assert response.status_code == 422
    assert any(error["loc"] == [required] for error in response.json()["detail"])
    if method == "put":
        assert client.get(url).json() == created
    else:
        assert client.get(url).json() == before


def test_empty_update(client, resource):
    url, key, _, payload, _ = resource
    created = create(client, url, payload)
    item_url = url + str(created[key])
    response = client.put(item_url, json={})
    assert response.status_code == 400
    assert client.get(item_url).json() == created


def test_pagination(client):
    assert client.get("/api/trajets/").json() == []
    rows = [create(client, "/api/trajets/", {"nom_trajet": f"Trajet {i}"}) for i in range(4)]
    response = client.get("/api/trajets/", params={"skip": 1, "limit": 2})
    assert response.status_code == 200
    assert response.json() == rows[1:3]
    assert client.get("/api/trajets/", params={"limit": 0}).json() == []
    assert client.get("/api/trajets/", params={"skip": 10}).json() == []


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_invalid_identifier(client, method):
    kwargs = {"json": {"nom_trajet": "Test"}} if method == "put" else {}
    assert getattr(client, method)("/api/trajets/invalide", **kwargs).status_code == 422


@pytest.mark.parametrize("value", ["invalide", "2026-02-30"])
def test_invalid_date(client, value):
    response = client.post("/api/robots/", json={
        "nom_robot": "Test", "modele": "V1", "statut_robot": "pret",
        "date_mise_service": value,
    })
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["date_mise_service"]


def test_nullable_field_can_be_cleared(client):
    row = create(client, "/api/trajets/", {"nom_trajet": "Test", "description_trajet": "Texte"})
    url = f"/api/trajets/{row['id_trajet']}"
    response = client.put(url, json={"description_trajet": None})
    assert response.status_code == 200
    assert response.json()["description_trajet"] is None
    assert client.get(url).json()["description_trajet"] is None
