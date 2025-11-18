from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PathwayMembership(Base):
    __tablename__ = "pathway_memberships"

    id: Mapped[int] = mapped_column(primary_key=True)
    protein_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    pathway_id: Mapped[str] = mapped_column(String(30), nullable=False)  # 'sce00190', 'R-HSA-109581'
    pathway_name: Mapped[str] = mapped_column(Text, nullable=False)
    pathway_source: Mapped[str] = mapped_column(String(20), nullable=False)  # 'KEGG', 'Reactome'
    pathway_url: Mapped[str | None] = mapped_column(Text)

    protein: Mapped["Protein"] = relationship(back_populates="pathway_memberships")

    __table_args__ = (
        UniqueConstraint("protein_id", "pathway_id"),
        Index("idx_pathway_memberships_protein", "protein_id"),
    )
