from app import models

from app.schemas.resources import build_schemas
from app.routers.crud_factory import create_crud_router


def build_resource_router(model, prefix: str, tag: str):
    """
    Associe un modèle à ses schémas et crée son routeur CRUD.
    """

    create_schema, update_schema, read_schema = build_schemas(model)

    return create_crud_router(
        model=model,
        create_schema=create_schema,
        update_schema=update_schema,
        read_schema=read_schema,
        prefix=prefix,
        tags=[tag]
    )


# ROBOT
robots_router = build_resource_router(
    models.Robot,
    "/robots",
    "Robots"
)

# PARCELLE
parcelles_router = build_resource_router(
    models.Parcelle,
    "/parcelles",
    "Parcelles"
)

# TRAJET
trajets_router = build_resource_router(
    models.Trajet,
    "/trajets",
    "Trajets"
)

# MISSION
missions_router = build_resource_router(
    models.Mission,
    "/missions",
    "Missions"
)

# NAVIGATION
navigations_router = build_resource_router(
    models.Navigation,
    "/navigations",
    "Navigations"
)

# DÉTECTION
detections_router = build_resource_router(
    models.Detection,
    "/detections",
    "Détections"
)

# ACTION ROBOT
actions_router = build_resource_router(
    models.ActionRobot,
    "/actions",
    "Actions robot"
)

# MAINTENANCE
maintenances_router = build_resource_router(
    models.Maintenance,
    "/maintenances",
    "Maintenances"
)

# INCIDENT
incidents_router = build_resource_router(
    models.Incident,
    "/incidents",
    "Incidents"
)

# HISTORIQUE DES MISSIONS
historique_router = build_resource_router(
    models.HistoriqueMission,
    "/historique-missions",
    "Historique des missions"
)