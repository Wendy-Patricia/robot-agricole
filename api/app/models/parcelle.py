from decimal import Decimal

from sqlalchemy import CheckConstraint, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Parcelle(Base):
    __tablename__ = "parcelle"

    __table_args__ = (
        CheckConstraint(
            "surface_m2 > 0",
            name="chk_parcelle_surface"
        ),
    )

    id_parcelle: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    nom_parcelle: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    surface_m2: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    culture: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    missions: Mapped[list["Mission"]] = relationship(
        back_populates="parcelle"
    )