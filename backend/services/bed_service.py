from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.entities.bed import Bed
from backend.exceptions.custom_exception import DuplicateBedException
from backend.schemas.request.bed_request import BedCreateRequest


def create_bed(request: BedCreateRequest, db: Session) -> None:
    bed = Bed(
        bed_id=request.bed_id,
        node_id=request.node_id,
        nickname=request.nickname,
        age=request.age,
        disease=request.disease,
    )

    try:
        db.add(bed)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DuplicateBedException(request.bed_id)

def get_beds(db: Session):
    beds = db.query(Bed).all()

    return {
            "beds": beds
    }