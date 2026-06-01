# Database connection setup using SQLAlchemy.

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

# Dependency used by FastAPI endpoints to yield a database session.


def get_db():
    # Yield a database session for request handling.
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
