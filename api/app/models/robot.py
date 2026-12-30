from datetime import date

from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Robot(Base):
    __tablename__ = "robot"

    id_robot: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    nom_robot: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    modele: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    statut_robot: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    date_mise_service: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    missions: Mapped[list["Mission"]] = relationship(
        back_populates="robot"
    )

    maintenances: Mapped[list["Maintenance"]] = relationship(
        back_populates="robot"
    )

    incidents: Mapped[list["Incident"]] = relationship(
        back_populates="robot"
    )