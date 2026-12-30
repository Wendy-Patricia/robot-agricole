from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Detection(Base):
    __tablename__ = "detection"

    __table_args__ = (
        CheckConstraint(
            "confiance BETWEEN 0 AND 1",
            name="chk_detection_confiance"
        ),
        CheckConstraint(
            "largeur > 0 AND hauteur > 0",
            name="chk_detection_dimensions"
        ),
    )

    id_detection: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    date_detection: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    classe_detectee: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    confiance: Mapped[Decimal] = mapped_column(
        Numeric(5, 4),
        nullable=False
    )

    x_centre: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    y_centre: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    largeur: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    hauteur: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    id_mission: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "mission.id_mission",
            name="fk_detection_mission"
        ),
        nullable=False
    )

    mission: Mapped["Mission"] = relationship(
        back_populates="detections"
    )

    actions: Mapped[list["ActionRobot"]] = relationship(
        back_populates="detection"
    )