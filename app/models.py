from pydantic import BaseModel, Field
from typing import Annotated, Optional


class AuditRequest(BaseModel):
    industry: str = Field(
        ..., description="restaurant | property_manager | agency | retail | generic"
    )
    business_name: Optional[str] = None
    # Constrain each option_index (0–10 headroom; scoring guards the per-question upper
    # bound). ge/le must sit on the value type, not the dict, or pydantic v2 500s.
    answers: dict[str, Annotated[int, Field(ge=0, le=10)]] = Field(
        ..., description="{question_id: option_index}"
    )


class ReportRequest(BaseModel):
    slug: str


class CategoryResult(BaseModel):
    key: str
    label: str
    score: float
    opportunity: float


class Recommendation(BaseModel):
    priority: str
    title: str
    description: str
    tool_hint: str
    category: str


class AuditResult(BaseModel):
    slug: str
    industry: str
    business_name: Optional[str]
    overall_score: float
    overall_opportunity: float
    categories: list[CategoryResult]
    recommendations: dict[str, list[Recommendation]]
    top_priorities: list[Recommendation]
    created_at: str
