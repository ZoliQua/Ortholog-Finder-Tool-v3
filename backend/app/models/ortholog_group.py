from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrthologGroup(Base):
    __tablename__ = "ortholog_groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # 'KOG0583'
    source: Mapped[str] = mapped_column(String(20), nullable=False)  # 'eggnog', 'oma', 'orthodb'
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    members: Mapped[list["OrthologGroupMember"]] = relationship(back_populates="group")

    def __repr__(self) -> str:
        return f"<OrthologGroup {self.external_id} ({self.source})>"


class OrthologGroupMember(Base):
    __tablename__ = "ortholog_group_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    ortholog_group_id: Mapped[int] = mapped_column(ForeignKey("ortholog_groups.id"))
    protein_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))

    group: Mapped["OrthologGroup"] = relationship(back_populates="members")
    protein: Mapped["Protein"] = relationship()

    __table_args__ = (UniqueConstraint("ortholog_group_id", "protein_id"),)
