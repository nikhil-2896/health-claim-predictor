import hmac

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile

from app import config
from app.clause_splitter import split_into_clauses
from app.llm import GeminiClient
from app.pdf_extract import PdfError, clean_pages, extract_pages, find_scanned_pages
from app.rule_extractor import extract_rules
from app.rule_models import AnalysisResponse
from app.schemas import Clause, ExtractResponse

MAX_BYTES = 10 * 1024 * 1024

app = FastAPI(title="Claim Predictor AI Service")


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = config.AI_SERVICE_API_KEY
    if expected and (not x_api_key or not hmac.compare_digest(x_api_key, expected)):
        raise HTTPException(status_code=401, detail="Unauthorized")


def _read_pages(file: UploadFile) -> list[str]:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB)")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    try:
        return clean_pages(extract_pages(data))
    except PdfError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Plain `def` (not async): PDF parsing and the blocking HTTP call to the LLM run in
# worker threads, so one slow request does not block the event loop.
@app.post("/extract", response_model=ExtractResponse, dependencies=[Depends(require_api_key)])
def extract(file: UploadFile = File(...)) -> ExtractResponse:
    pages = _read_pages(file)
    clauses = [Clause(**c) for c in split_into_clauses(pages)]
    return ExtractResponse(
        page_count=len(pages),
        scanned_pages=find_scanned_pages(pages),
        clause_count=len(clauses),
        clauses=clauses,
    )


@app.post("/analyze-policy", response_model=AnalysisResponse, dependencies=[Depends(require_api_key)])
def analyze_policy(file: UploadFile = File(...)) -> AnalysisResponse:
    if not config.GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="AI provider is not configured")
    pages = _read_pages(file)
    clauses = split_into_clauses(pages)
    result = extract_rules(clauses, GeminiClient())
    return AnalysisResponse(
        page_count=len(pages),
        scanned_pages=find_scanned_pages(pages),
        clause_count=len(clauses),
        clauses_sent=result.clauses_sent,
        batches=result.batches,
        clauses=[Clause(**c) for c in clauses],
        rules=result.rules,
        rejected=result.rejected,
        errors=result.errors,
    )