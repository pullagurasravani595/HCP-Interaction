"""
Database wiring.

If you've only used Mongoose before: SQLAlchemy is the ORM, `Base` is like a
Mongoose schema base, and `SessionLocal` is roughly the equivalent of your
Mongo connection - you open a "session" per request instead of just calling
Model.find() directly.

For local dev without installing Postgres, you can swap the URL for:
    DATABASE_URL = "sqlite:///./hcp_crm.db"
and everything below keeps working unchanged.
"""
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hcp_crm.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency - injected into route handlers, like a middleware
    that attaches `req.db` in Express, except done via dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
