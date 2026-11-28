from typing import Literal

from pydantic import BaseModel, Field

Unit = Literal["mm", "cm", "m", "in", "ft"]


class SizeParseIn(BaseModel):
    text: str = Field(min_length=1, max_length=100, examples=["8x4 ft, 18mm", "2440 x 1220 x 18 mm"])
    default_unit: Unit | None = Field(default=None, description="Used for numbers written without a unit")


class SizeParseOut(BaseModel):
    """Prefills the listing form; the seller still confirms every field (D2)."""

    length_mm: int | None = Field(description="Always the longer side")
    width_mm: int | None
    thickness_mm: int | None


class ConvertIn(BaseModel):
    value: str | float = Field(examples=["3/4", "1 1/2", 18, "4' 6\""])
    unit: Unit = "mm"


class ConvertOut(BaseModel):
    mm: int
