"""Kontrollü sözlükler (needs §5.2, §5.3)."""

from enum import StrEnum


class TopLabel(StrEnum):
    NORMAL = "normal"
    ANOMALY = "anomaly"
    UNKNOWN = "unknown"


class DefectLabel(StrEnum):
    CRACK = "crack"
    CORROSION = "corrosion"
    DEFORMATION = "deformation"
    SCRATCH = "scratch"
    OTHER = "other"
    UNKNOWN_ANOMALY = "unknown_anomaly"


class Split(StrEnum):
    TRAIN = "train"
    DEV_SEARCH = "dev_search"
    DEV_CONFIRM = "dev_confirm"
    FINAL_TEST = "final_test"


class AnnotationStatus(StrEnum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    WEAK = "weak"


class AssetType(StrEnum):
    IMAGE = "image"
    MASK = "mask"


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Disposition(StrEnum):
    FLAGGED = "flagged"
    QUARANTINED = "quarantined"
    ACCEPTED = "accepted"


class ActionFamily(StrEnum):
    """needs §11.1 eylem aileleri."""

    DATA = "D"
    MODEL = "M"
    ANALYSIS = "A"
    STOP = "STOP"
