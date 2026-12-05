from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "photobook.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def ensure_schema_columns():
    with engine.begin() as conn:
        tables = {row[0] for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
        if "categories" in tables:
            cat_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(categories)"))}
            if "image" not in cat_cols:
                conn.execute(text("ALTER TABLE categories ADD COLUMN image VARCHAR(255)"))
        if "reviews" in tables:
            rev_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(reviews)"))}
            if "is_published" not in rev_cols:
                conn.execute(text("ALTER TABLE reviews ADD COLUMN is_published BOOLEAN NOT NULL DEFAULT 1"))
        if "cart_items" in tables:
            cols = {row[1] for row in conn.execute(text("PRAGMA table_info(cart_items)"))}
            if "comment" not in cols:
                conn.execute(text("ALTER TABLE cart_items ADD COLUMN comment VARCHAR(400) DEFAULT ''"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
