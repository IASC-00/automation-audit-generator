from pydantic import BaseModel, Field
from typing import Optional


class AuditRequest(BaseModel):
    industry: str = Field(
        ..., description="restaurant | property_manager | agency | retail | generic"
    )
    business_name: Optional[str] = None
    answers: dict[str, int] = Field(..., description="{question_id: option_index}", ge=0, le=3)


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
