from backend.config.database import engine
from backend.config.database import Base
from fastapi import FastAPI
from backend.entities.bed import Bed
from backend.controllers.bed_controller import bed_router

app = FastAPI()

Base.metadata.create_all(bind=engine)

app.include_router(bed_router)

@app.get("/")
def health():
    return {"message": "Hello World"}

