from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship


from app.database import Base


class ActionRobot(Base):
    __tablename__ = "action_robot"

    id_action: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    date_action: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    type_action: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    resultat_action: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    id_detection: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "detection.id_detection",
            name="fk_action_detection"
        ),
        nullable=True
    )

    id_mission: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "mission.id_mission",
            name="fk_action_mission"
        ),
        nullable=False
    )

    detection: Mapped["Detection | None"] = relationship(
        back_populates="actions"
    )

    mission: Mapped["Mission"] = relationship(
        back_populates="actions"
    )