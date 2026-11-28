from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.core.geo import Pin

Tag = Field(default_factory=list, max_length=20)


def _clean(tags: list[str]) -> list[str]:
    seen: list[str] = []
    for t in tags:
        t = t.strip().lower()
        if t and t not in seen and len(t) <= 50:
            seen.append(t)
    return seen


class PreferencesIn(BaseModel):
    """PUT replaces the whole preferences record. Every field is optional (skippable onboarding)."""

    spaces: list[str] = Tag
    styles: list[str] = Tag
    colours: list[str] = Tag
    categories: list[str] = Tag
    budget_min: int | None = Field(default=None, ge=0)
    budget_max: int | None = Field(default=None, ge=0)
    skill_level: Literal["beginner", "intermediate", "advanced"] | None = None
    location: Pin | None = Field(default=None, description="Buyer pin for distance and delivery estimates (D6)")

    @model_validator(mode="after")
    def _check(self):
        if self.budget_min is not None and self.budget_max is not None and self.budget_min > self.budget_max:
            raise ValueError("budget_min must not exceed budget_max")
        for f in ("spaces", "styles", "colours", "categories"):
            setattr(self, f, _clean(getattr(self, f)))
        return self


class PreferencesOut(BaseModel):
    spaces: list[str] = []
    styles: list[str] = []
    colours: list[str] = []
    categories: list[str] = []
    budget_min: int | None = None
    budget_max: int | None = None
    skill_level: str | None = None
    location: Pin | None = None
