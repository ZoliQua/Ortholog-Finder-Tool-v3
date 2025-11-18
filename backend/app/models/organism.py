from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Organism(Base):
    __tablename__ = "organisms"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(2), unique=True, nullable=False)  # 'sc', 'sp'
    code_upper: Mapped[str] = mapped_column(String(2), nullable=False)  # 'SC', 'SP'
    name_short: Mapped[str] = mapped_column(String(20), nullable=False)  # 'S.cerevisiae'
    name_full: Mapped[str] = mapped_column(String(100), nullable=False)  # 'Saccharomyces cerevisiae'
    taxonomy_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    is_original: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    proteins: Mapped[list["Protein"]] = relationship(back_populates="organism")

    def __repr__(self) -> str:
        return f"<Organism {self.code_upper}: {self.name_short}>"
