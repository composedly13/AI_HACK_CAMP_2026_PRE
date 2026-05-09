from backend.config.database import engine
from backend.config.database import Base
from fastapi import FastAPI
from backend.entities.bed import Bed
from backend.entities.analysis_result import AnalysisResult
from backend.controllers.bed_controller import bed_router
from backend.controllers.csi_controller import csi_router
from backend.exceptions.global_handler import register_exception_handlers

app = FastAPI()

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

register_exception_handlers(app)

app.include_router(bed_router)
app.include_router(csi_router)

@app.get("/")
def health():
    return {"message": "Hello World"}
