"""GO Slim pre-computed results for MODE B (GO Extension Tool)."""

from sqlalchemy import Column, Float, Integer, String, Text
from app.database import Base


class GoSlimResult(Base):
    __tablename__ = "go_slim_results"

    id = Column(Integer, primary_key=True)
    go_term_id = Column(String(12), nullable=False, index=True)  # GO:0006914
    go_term_name = Column(String(200))
    data_date = Column(String(7), nullable=False, index=True)  # 2022-01, 2024-02, 2026-02
    kog_group_id = Column(String(20), nullable=False)  # KOG4493
    avg_hm = Column(Float)
    total_hm = Column(Float)
    hit_proteins = Column(Integer)
    total_proteins = Column(Integer)
    hit_species = Column(Integer)
    total_species = Column(Integer)
    # Per-species data stored as JSON text
    per_species_total = Column(Text)  # JSON: {"at": "F4K265", "ce": "Q95XH2", ...}
    per_species_hit = Column(Text)    # JSON: {"at": "F4K265", "ce": "Q95XH2", ...}

    __table_args__ = (
        # Unique constraint: one row per GO term + date + KOG group
        {"sqlite_autoincrement": True},
    )
