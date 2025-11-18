from sqlalchemy import Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import JSON

from app.database import Base


class ScreenDataset(Base):
    __tablename__ = "screen_datasets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)  # 'Jorgensen et al., 2002'
    organism_id: Mapped[int] = mapped_column(ForeignKey("organisms.id"))
    pubmed_id: Mapped[str | None] = mapped_column(String(15))
    description: Mapped[str | None] = mapped_column(Text)
    screen_type: Mapped[str | None] = mapped_column(String(50))  # 'cell_size', 'cell_cycle'

    organism: Mapped["Organism"] = relationship()
    hits: Mapped[list["ScreenHit"]] = relationship(back_populates="dataset")

    def __repr__(self) -> str:
        return f"<ScreenDataset {self.name}>"


class ScreenHit(Base):
    __tablename__ = "screen_hits"

    id: Mapped[int] = mapped_column(primary_key=True)
    screen_dataset_id: Mapped[int] = mapped_column(ForeignKey("screen_datasets.id"))
    protein_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    hit_type: Mapped[str | None] = mapped_column(String(20))  # 'FIRST', 'JORGENSEN'
    ranking_score: Mapped[float | None] = mapped_column(Float)
    additional_data: Mapped[dict | None] = mapped_column(JSON)

    dataset: Mapped["ScreenDataset"] = relationship(back_populates="hits")
    protein: Mapped["Protein"] = relationship()

    __table_args__ = (
        UniqueConstraint("screen_dataset_id", "protein_id"),
        Index("idx_screen_hits_protein", "protein_id"),
    )
