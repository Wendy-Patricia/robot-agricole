from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Maintenance(Base):
    __tablename__ = "maintenance"

    id_maintenance: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    date_intervention: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    type_maintenance: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description_maintenance: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    id_robot: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "robot.id_robot",
            name="fk_maintenance_robot"
        ),
        nullable=False
    )

    robot: Mapped["Robot"] = relationship(
        back_populates="maintenances"
    )