"""SQLAlchemy engine, session factory, and database dependency."""

from collections.abc import Generator
import logging
import os

from dotenv import load_dotenv
from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.database.base import Base

logger = logging.getLogger(__name__)

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = (
    create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=5,
        pool_recycle=1800,
    )
    if DATABASE_URL
    else None
)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and always close it after the request."""
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="DATABASE_URL is not configured.",
        )

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> dict[str, str]:
    """Check PostgreSQL connectivity and return the current database name."""
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail="DATABASE_URL is not configured.",
        )

    try:
        with engine.connect() as connection:
            database_name = connection.execute(text("SELECT current_database()")).scalar_one()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed.",
        ) from exc

    return {"status": "connected", "database": str(database_name)}


def create_database_tables() -> None:
    """Create application tables for local development and hardware testing."""
    if engine is not None:
        try:
            Base.metadata.create_all(bind=engine)
        except SQLAlchemyError:
            logger.exception(
                "Could not create database tables during startup. "
                "Database-backed endpoints will remain unavailable."
            )
