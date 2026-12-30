from fastapi import FastAPI
from sqlalchemy import text
from app.database import engine
from app.routers.resources import (
    robots_router,
    parcelles_router,
    trajets_router,
    missions_router,
    navigations_router,
    detections_router,
    actions_router,
    maintenances_router,
    incidents_router,
    historique_router
)




app = FastAPI(
    title="Robot Agricole API",
    description="API de gestion du robot agricole",
    version="1.0.0"
)

# Enregistrement des routes CRUD
app.include_router(robots_router, prefix="/api")
app.include_router(parcelles_router, prefix="/api")
app.include_router(trajets_router, prefix="/api")
app.include_router(missions_router, prefix="/api")
app.include_router(navigations_router, prefix="/api")
app.include_router(detections_router, prefix="/api")
app.include_router(actions_router, prefix="/api")
app.include_router(maintenances_router, prefix="/api")
app.include_router(incidents_router, prefix="/api")
app.include_router(historique_router, prefix="/api")

@app.get("/")
def root():
    return {
        "message": "Robot Agricole API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception as error:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(error)
        }