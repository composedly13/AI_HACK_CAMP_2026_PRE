from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.sql import func

from backend.config.database import Base


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    __table_args__ = (
        CheckConstraint(
            "analysis_level IN ('NORMAL', 'CAUTION', 'DANGER')",
            name="check_analysis_level",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    bed_id = Column(Integer, ForeignKey("beds.id"), nullable=False)
    raw_output = Column(Text, nullable=False)
    analysis_level = Column(String, nullable=False)
    secure_log = Column(LargeBinary, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
