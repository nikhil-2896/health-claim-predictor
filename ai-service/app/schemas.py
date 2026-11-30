from pydantic import BaseModel


class Clause(BaseModel):
    index: int
    label: str | None
    section: str | None
    page: int
    text: str


class ExtractResponse(BaseModel):
    page_count: int
    scanned_pages: list[int]
    clause_count: int
    clauses: list[Clause]