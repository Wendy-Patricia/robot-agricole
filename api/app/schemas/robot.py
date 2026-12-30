
from datetime import date

from pydantic import BaseModel, ConfigDict


class RobotBase(BaseModel):
    nom_robot: str
    modele: str
    statut_robot: str
    date_mise_service: date


class RobotCreate(RobotBase):
    pass


class RobotUpdate(BaseModel):
    nom_robot: str | None = None
    modele: str | None = None
    statut_robot: str | None = None
    date_mise_service: date | None = None


class RobotRead(RobotBase):
    id_robot: int

    model_config = ConfigDict(from_attributes=True)
