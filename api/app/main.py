from fastapi import FastAPI

app = FastAPI(
    title="Robot Agricole API",
    description="API de gestion du robot agricole",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Robot Agricole API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}