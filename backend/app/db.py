import time
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .settings import DATABASE_URL

class Base(DeclarativeBase):
    pass

engine = None
SessionLocal = None

def connect():
    global engine, SessionLocal
    if engine is None:
        engine = create_engine(DATABASE_URL, pool_pre_ping=True)
        SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
        for attempt in range(20):
            try:
                with engine.connect():
                    return
            except Exception:
                if attempt == 19:
                    raise
                time.sleep(1)
