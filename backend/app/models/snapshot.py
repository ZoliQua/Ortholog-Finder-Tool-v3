from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import JSON

from app.database import Base


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    query_parameters: Mapped[dict] = mapped_column(JSON, nullable=False)
    api_versions: Mapped[dict] = mapped_column(JSON, nullable=False)
    database_versions: Mapped[dict] = mapped_column(JSON, nullable=False)
    organism_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    result_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    venn_data: Mapped[dict | None] = mapped_column(JSON)
    network_data: Mapped[dict | None] = mapped_column(JSON)
    export_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)

    def __repr__(self) -> str:
        return f"<Snapshot {self.title} ({self.created_at})>"
