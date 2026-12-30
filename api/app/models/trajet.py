from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Trajet(Base):
    __tablename__ = "trajet"

    id_trajet: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    nom_trajet: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description_trajet: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    missions: Mapped[list["Mission"]] = relationship(
        back_populates="trajet"
    )