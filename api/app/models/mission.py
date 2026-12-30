from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base



class Mission(Base):
    __tablename__ = "mission"

    __table_args__ = (
        CheckConstraint(
            "date_fin IS NULL OR date_fin >= date_debut",
            name="chk_mission_dates"
        ),
    )

    id_mission: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    type_mission: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    date_debut: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    date_fin: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    statut_mission: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    id_robot: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("robot.id_robot", name="fk_mission_robot"),
        nullable=False
    )

    id_trajet: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("trajet.id_trajet", name="fk_mission_trajet"),
        nullable=True
    )

    id_parcelle: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("parcelle.id_parcelle", name="fk_mission_parcelle"),
        nullable=False
    )

    robot: Mapped["Robot"] = relationship(
        back_populates="missions"
    )

    trajet: Mapped["Trajet | None"] = relationship(
        back_populates="missions"
    )

    parcelle: Mapped["Parcelle"] = relationship(
        back_populates="missions"
    )

    navigations: Mapped[list["Navigation"]] = relationship(
        back_populates="mission"
    )

    detections: Mapped[list["Detection"]] = relationship(
        back_populates="mission"
    )

    actions: Mapped[list["ActionRobot"]] = relationship(
        back_populates="mission"
    )

    incidents: Mapped[list["Incident"]] = relationship(
        back_populates="mission"
    )

    historique: Mapped[list["HistoriqueMission"]] = relationship(
        back_populates="mission"
    )