import os
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import create_engine

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://user:1234@db:5432/csi_db"
)

engine = create_engine(DATABASE_URL) # DB 연결 정보, 커넥션 관리 

SessionLocal = sessionmaker(
    autocommit=False ,
    autoflush=False,
    bind=engine) # Transaction

Base = declarative_base()

def get_db():
    db = SessionLocal()

    try: 
        yield db
    finally:
        db.close()