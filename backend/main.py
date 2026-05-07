from backend.config.database import engine
from backend.config.database import Base
from fastapi import FastAPI
from backend.entities.bed import Bed

app = FastAPI()

Base.metadata.create_all(bind=engine)

@app.get("/")
def health():
    return {"message": "Hello World"}

