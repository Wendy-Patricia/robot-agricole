from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Incident(Base):
    __tablename__ = "incident"

    id_incident: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    date_incident: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    code_erreur: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    gravite: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    description_incident: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    id_robot: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "robot.id_robot",
            name="fk_incident_robot"
        ),
        nullable=False
    )

    id_mission: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "mission.id_mission",
            name="fk_incident_mission"
        ),
        nullable=True
    )

    robot: Mapped["Robot"] = relationship(
        back_populates="incidents"
    )

    mission: Mapped["Mission | None"] = relationship(
        back_populates="incidents"
    )