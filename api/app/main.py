from fastapi import FastAPI
from sqlalchemy import text
from app.database import engine
from api.app.routers import robot
from app.routers import parcelles





app = FastAPI(
    title="Robot Agricole API",
    description="API de gestion du robot agricole",
    version="1.0.0"
)

app.include_router(robot.router)
app.include_router(parcelles.router)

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