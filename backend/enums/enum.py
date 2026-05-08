from enum import Enum

class RiskLevel(str, Enum):
    NOMRAL = "NORMAL"
    CAUTION = "CAUTION"
    DANGER = "DANGER"