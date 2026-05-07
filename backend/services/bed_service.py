from sqlalchemy.orm import Session

from backend.entities.bed import Bed
from backend.schemas.request.bed_request import BedCreateRequest

def create_bed(request: BedCreateRequest, db: Session) -> None:
    bed = Bed(
        bed_id = request.bed_id,
        nickname = request.nickname,
        age = request.age,
        disease = request.disease
    )

    db.add(bed)
    db.commit()