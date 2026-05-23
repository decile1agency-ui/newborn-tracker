from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.config import settings
from src.db.models import Base


def _fix_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


engine = create_engine(_fix_url(settings.database_url))
SessionLocal = sessionmaker(bind=engine)


def init_db():
    Base.metadata.create_all(engine)
