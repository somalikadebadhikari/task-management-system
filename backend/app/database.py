import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

def _clean_url(raw: str) -> str:
    """Forgive copy-paste leftovers: spaces, quotes, and Neon's `psql '...'` wrapper."""
    url = raw.strip()
    if url.startswith("psql "):
        url = url[5:]
    url = url.strip().strip("'\"").strip()
    # Hosted databases hand out "postgres://" or "postgresql://" addresses; this app uses the psycopg 3 driver.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url[len(prefix):]
    return url


DATABASE_URL = _clean_url(os.getenv("DATABASE_URL", ""))
if not DATABASE_URL.startswith("postgresql"):
    # Say what is wrong without printing the value, which contains the password.
    raise RuntimeError(
        "DATABASE_URL is missing or not a Postgres address. It must start with postgresql:// "
        f"(got {'nothing' if not DATABASE_URL else repr(DATABASE_URL[:12] + '...')}). "
        "Set it in backend/.env locally, or in the Environment settings of your host."
    )

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# FastAPI dependency: gives each request its own DB session, closes it after
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
