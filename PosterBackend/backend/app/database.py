"""
Database configuration and session management.
Supports SQLite (dev) and PostgreSQL (production).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.config import settings
from app.models.base import Base


def get_engine():
    """
    Create database engine based on DATABASE_URL.
    Automatically configures for SQLite or PostgreSQL.
    """
    database_url = settings.DATABASE_URL
    
    # SQLite needs special connect_args
    if database_url.startswith("sqlite"):
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            echo=False  # Set to True for SQL debugging
        )
    else:
        # PostgreSQL or other databases
        engine = create_engine(
            database_url,
            pool_pre_ping=True,  # Check connection health
            pool_size=5,
            max_overflow=10,
            echo=False
        )
    
    return engine


# Create engine and session factory
engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency injection for database session.
    Usage in FastAPI routes:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Initialize database - create all tables.
    Called on application startup.
    """
    Base.metadata.create_all(bind=engine)


def drop_db() -> None:
    """
    Drop all tables. USE WITH CAUTION!
    """
    Base.metadata.drop_all(bind=engine)
