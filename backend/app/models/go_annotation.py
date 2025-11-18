from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class GoAnnotation(Base):
    __tablename__ = "go_annotations"

    id: Mapped[int] = mapped_column(primary_key=True)
    protein_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    go_term_id: Mapped[str] = mapped_column(String(12), nullable=False)  # 'GO:0006914'
    go_term_name: Mapped[str | None] = mapped_column(String(200))
    go_aspect: Mapped[str | None] = mapped_column(String(1))  # 'P', 'F', 'C'
    evidence_code: Mapped[str | None] = mapped_column(String(10))
    source: Mapped[str | None] = mapped_column(String(50))

    protein: Mapped["Protein"] = relationship(back_populates="go_annotations")

    __table_args__ = (
        UniqueConstraint("protein_id", "go_term_id"),
        Index("idx_go_annotations_protein", "protein_id"),
        Index("idx_go_annotations_term", "go_term_id"),
    )
