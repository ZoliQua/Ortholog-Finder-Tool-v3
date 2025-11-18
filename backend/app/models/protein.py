from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Protein(Base):
    __tablename__ = "proteins"

    id: Mapped[int] = mapped_column(primary_key=True)
    uniprot_accession: Mapped[str] = mapped_column(String(15), unique=True, nullable=False)
    gene_name: Mapped[str | None] = mapped_column(String(50))
    protein_name: Mapped[str | None] = mapped_column(Text)
    organism_id: Mapped[int] = mapped_column(ForeignKey("organisms.id"))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    organism: Mapped["Organism"] = relationship(back_populates="proteins")
    go_annotations: Mapped[list["GoAnnotation"]] = relationship(back_populates="protein")
    pathway_memberships: Mapped[list["PathwayMembership"]] = relationship(back_populates="protein")

    __table_args__ = (Index("idx_proteins_organism", "organism_id"),)

    def __repr__(self) -> str:
        return f"<Protein {self.uniprot_accession} ({self.gene_name})>"
