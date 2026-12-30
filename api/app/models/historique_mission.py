from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class HistoriqueMission(Base):
    __tablename__ = "historique_mission"

    id_evenement: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    date_evenement: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    etat_mission: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    id_mission: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "mission.id_mission",
            name="fk_historique_mission"
        ),
        nullable=False
    )

    mission: Mapped["Mission"] = relationship(
        back_populates="historique"
    )