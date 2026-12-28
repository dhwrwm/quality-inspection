from enum import StrEnum


class DefectType(StrEnum):
    """The fixed defect taxonomy, shared by AI predictions and human decisions.

    Adding a value also needs a handwritten migration for the CHECK constraints.
    """

    SCRATCH = "Scratch"
    DENT = "Dent"
    PAINT_ISSUE = "Paint Issue"
    MISSING_COMPONENT = "Missing Component"
    NO_DEFECT = "No Defect"
