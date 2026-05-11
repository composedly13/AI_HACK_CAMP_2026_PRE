
from backend.config.redis import redis_client
from backend.config.redis_streams import CSI_STREAM_NAME
from backend.config.database import engine
from backend.config.database import Base
from fastapi import FastAPI
from backend.entities.bed import Bed
from backend.entities.analysis_result import AnalysisResult
from backend.controllers.bed_controller import bed_router
from backend.controllers.csi_controller import csi_router
from backend.controllers.alert_controller import alert_router
from backend.exceptions.global_handler import register_exception_handlers

app = FastAPI()

redis_client.delete(CSI_STREAM_NAME)

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

register_exception_handlers(app)

app.include_router(bed_router)
app.include_router(csi_router)
app.include_router(alert_router)

@app.get("/")
def health():
    return {"message": "Hello World"}
