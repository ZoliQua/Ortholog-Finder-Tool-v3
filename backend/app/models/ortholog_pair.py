from sqlalchemy import Float, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrthologPair(Base):
    __tablename__ = "ortholog_pairs"

    id: Mapped[int] = mapped_column(primary_key=True)
    protein_a_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    protein_b_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    sources: Mapped[str] = mapped_column(Text, nullable=False)  # JSON: ["HomoloGene", "inParanoid"]
    score: Mapped[float | None] = mapped_column(Float)
    ortholog_group_id: Mapped[int | None] = mapped_column(ForeignKey("ortholog_groups.id"))

    protein_a: Mapped["Protein"] = relationship(foreign_keys=[protein_a_id])
    protein_b: Mapped["Protein"] = relationship(foreign_keys=[protein_b_id])
    ortholog_group: Mapped["OrthologGroup | None"] = relationship()

    __table_args__ = (
        UniqueConstraint("protein_a_id", "protein_b_id"),
        Index("idx_ortholog_pairs_a", "protein_a_id"),
        Index("idx_ortholog_pairs_b", "protein_b_id"),
    )
