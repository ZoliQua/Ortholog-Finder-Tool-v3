"""
Synchronous database helpers for import scripts.

Uses sync SQLAlchemy to reuse the same models and DB file as the FastAPI app.
"""

import sys
from pathlib import Path

# Add backend to path so we can import app.models
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base
from app.models import (
    GoAnnotation,
    Interaction,
    Organism,
    OrthologGroup,
    OrthologGroupMember,
    OrthologPair,
    PathwayMembership,
    Protein,
)

DB_PATH = BACKEND_DIR / "data" / "ortholog.db"
DB_URL = f"sqlite:///{DB_PATH}"

_engine = create_engine(DB_URL, echo=False)
_session_factory = sessionmaker(bind=_engine, expire_on_commit=False)


def get_engine():
    return _engine


def get_session() -> Session:
    return _session_factory()


def ensure_tables():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(_engine)


def load_organism_map(session: Session) -> dict[str, int]:
    """Return {organism_code: organism_id} mapping."""
    orgs = session.query(Organism).all()
    return {o.code: o.id for o in orgs}


def load_protein_map(session: Session) -> dict[str, int]:
    """Return {uniprot_accession: protein_id} mapping."""
    rows = session.execute(text("SELECT uniprot_accession, id FROM proteins")).fetchall()
    return {r[0]: r[1] for r in rows}


def clear_table(session: Session, model):
    """Delete all rows from a table."""
    count = session.query(model).count()
    if count > 0:
        session.query(model).delete()
        session.commit()
    return count


def bulk_insert(session: Session, objects: list, batch_size: int = 5000):
    """Insert objects in batches."""
    for i in range(0, len(objects), batch_size):
        session.bulk_save_objects(objects[i : i + batch_size])
        session.commit()
