"""FastAPI application entry point."""

from fastapi import FastAPI

from app.database.connection import check_database_connection, create_database_tables
from app.routers.adms import router as adms_router

app = FastAPI(
    title="ADMS Server",
    description="ADMS server for eSSL/ZKTeco biometric attendance devices.",
    version="0.2.0",
)
app.include_router(adms_router)
create_database_tables()


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    """Return basic server information."""
    return {
        "name": "ADMS Server",
        "status": "running",
        "version": app.version,
    }


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return application health without requiring the database."""
    return {"status": "healthy"}


@app.get("/db-check", tags=["system"])
def database_check() -> dict[str, str]:
    """Check database connectivity and report the connected database name."""
    return check_database_connection()
