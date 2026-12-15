import shutil
import os
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./mailtrace.db")

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def backup_database(backup_dir="backups"):
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"mailtrace_backup_{ts}.db")
    shutil.copy2("mailtrace.db", dest)
    return dest

def restore_database(backup_file_path: str):
    if not os.path.exists(backup_file_path):
        raise FileNotFoundError("Backup file not found")
    shutil.copy2(backup_file_path, "mailtrace.db")
    return True