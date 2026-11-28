"""GET /projects/for-me (task 4.5): the project feed ranked for one buyer with E11.

The score breakdown has no savings part: savings stay out of every response until
savings_verified is true (DB9). Once verified, savings feed the score through rank_w_savings.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import VERDICTS
from app.schemas.plans import DestinationOut
from app.schemas.templates import ProjectCard

Verdict = Literal[VERDICTS]  # type: ignore[valid-type]


class ForMeParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: list[str] = Field(default_factory=list, description="Template category slugs")
    lat: float | None = Field(default=None, ge=-90, le=90, description="Overrides the saved pin; give lng too")
    lng: float | None = Field(default=None, ge=-180, le=180)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _both(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Give both lat and lng, or neither")
        return self


class RankScoreOut(BaseModel):
    """Each part is 0 to 1, or null when it could not be worked out (it then counts as 0)."""

    score: float = Field(description="0 to 100, within the verdict")
    preference: float | None
    availability: float
    distance: float | None


class RankWeightsOut(BaseModel):
    savings: int
    preference: int
    availability: int
    distance: int


class ProjectForMe(ProjectCard):
    verdict: Verdict
    over_budget: bool
    total_cost: int = Field(description="Plan total at the default sizes, quantity 1; an estimate")
    seller_count: int
    rank: RankScoreOut
    rank_reasons: list[str]


class ForMePage(BaseModel):
    items: list[ProjectForMe]
    total: int
    limit: int
    offset: int
    destination: DestinationOut
    weights: RankWeightsOut = Field(description="From system_settings (E11)")
