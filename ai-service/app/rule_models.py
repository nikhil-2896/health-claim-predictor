from typing import Literal

from pydantic import BaseModel, Field

from app.schemas import Clause

RuleType = Literal[
    "ROOM_RENT_CAP",
    "COPAY",
    "INITIAL_WAITING",
    "SPECIFIC_WAITING",
    "PRE_EXISTING_WAITING",
    "SUBLIMIT",
    "EXCLUSION",
]
Unit = Literal[
    "INR",
    "INR_PER_DAY",
    "PERCENT",
    "PERCENT_OF_SUM_INSURED",
    "PERCENT_OF_SUM_INSURED_PER_DAY",
    "DAYS",
    "MONTHS",
    "NONE",
]
Condition = Literal["ALWAYS", "NON_NETWORK_HOSPITAL", "NETWORK_HOSPITAL", "OTHER"]
Confidence = Literal["HIGH", "MEDIUM", "LOW"]


class ExtractedRule(BaseModel):
    """One rule as returned by the LLM. This class is also the schema sent to the LLM."""

    rule_type: RuleType
    key: str | None = Field(
        description="Treatment, disease or room type the rule applies to, lowercase. null if it applies to the whole policy."
    )
    value: float | None = Field(description="The number as written in the clause. null if not stated or 'as per schedule'.")
    unit: Unit
    condition: Condition
    condition_text: str | None = Field(description="Explain the condition when condition is OTHER, otherwise null.")
    clause_index: int = Field(description="The n of the [CLAUSE n] this rule comes from.")
    evidence: list[str] = Field(
        description="One or more exact, contiguous quotes (each max 300 characters) copied from the clause text. For a list item: the sentence that introduces the list, then the item."
    )
    confidence: Confidence


class RuleExtraction(BaseModel):
    rules: list[ExtractedRule]


class VerifiedRule(ExtractedRule):
    needs_review: bool = False
    review_reason: str | None = None


class RejectedRule(BaseModel):
    rule: ExtractedRule
    reason: str


class AnalysisResponse(BaseModel):
    page_count: int
    scanned_pages: list[int]
    clause_count: int
    clauses_sent: int
    batches: int
    clauses: list[Clause]
    rules: list[VerifiedRule]
    rejected: list[RejectedRule]
    errors: list[str]