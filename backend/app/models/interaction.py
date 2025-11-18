from sqlalchemy import ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    protein_a_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    protein_b_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    combined_score: Mapped[int | None] = mapped_column(Integer)  # STRING 0-1000
    experimental_score: Mapped[int | None] = mapped_column(Integer)
    database_score: Mapped[int | None] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(20), default="STRING")

    protein_a: Mapped["Protein"] = relationship(foreign_keys=[protein_a_id])
    protein_b: Mapped["Protein"] = relationship(foreign_keys=[protein_b_id])

    __table_args__ = (
        UniqueConstraint("protein_a_id", "protein_b_id"),
        Index("idx_interactions_a", "protein_a_id"),
        Index("idx_interactions_b", "protein_b_id"),
    )
