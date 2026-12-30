from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Navigation(Base):
    __tablename__ = "navigation"

    __table_args__ = (
    )

    id_navigation: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    date_navigation: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    ligne_detectee: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    x_centre_ligne: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    x_centre_image: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    erreur_position: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    vitesse_moteur_gauche: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    vitesse_moteur_droit: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    direction: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    id_mission: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "mission.id_mission",
            name="fk_navigation_mission"
        ),
        nullable=True
    )

    mission: Mapped["Mission | None"] = relationship(
        back_populates="navigations"
    )