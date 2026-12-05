# Claim Predictor

**Estimate what your Indian health insurance policy will actually pay *before* hospital admission.**

Health insurance policy wordings are dozens of pages of legal fine print. Claim Predictor lets a policyholder upload their policy wording PDF, review the extracted financial rules alongside verbatim quotes from the policy, and run a deterministic payout estimate against a hospital cost estimate.

---

## How It Works

1. **Upload Policy PDF** — Upload your policy wording PDF (up to 10 MB).
2. **AI Clause Splitting & Rule Extraction** — The Python AI service extracts and cleans PDF text, splits it into clauses, filters out definitions/annexures/admin boilerplate, and uses Gemini structured outputs to extract:
   - `ROOM_RENT_CAP` (per-day room & ICU caps)
   - `COPAY` (always, network, non-network, or conditional)
   - `INITIAL_WAITING`, `PRE_EXISTING_WAITING`, `SPECIFIC_WAITING`
   - `SUBLIMIT` (INR or `%` of sum insured)
   - `EXCLUSION` (including standard `Code- ExclXX` clauses)
3. **Deterministic Verification & Risk Flags** — Every LLM-extracted rule must cite exact, contiguous quotes from its source clause. Ambiguous values, exclusions with exception wording (`unless`, `except`, etc.), cover-specific rules, and missing alternate limits (e.g., `1 Lakh` vs. `10% of Sum Insured`) are automatically flagged for human review.
4. **Review & Confirm Schedule** — In the web UI, review flagged rules against the quoted source clause, edit or reject any rule, and enter your policy start date, continuous cover date (for renewals), and sum insured.
5. **Deterministic Claim Estimate** — Enter the planned treatment, admission date, hospital network status, and hospital bill breakdown. The Java rules engine calculates `Insurer pays` vs. `You pay` in a fixed, auditable order:
   `Exclusion → Waiting Periods → Non-Payable Items → Room Rent Cap & Proportional Deduction → Treatment Sub-limit → Co-pay → Sum Insured Cap`.

---

## Tech Stack

| Component | Path | Stack |
| :--- | :--- | :--- |
| **Web UI** | `web/` | React 19, TypeScript, Vite 8, React Router 7 |
| **Backend API & Engine** | `backend/` | Java 21, Spring Boot 4.2, Spring Security (JWT), Flyway, PostgreSQL 16 |
| **AI Extraction Service** | `ai-service/` | Python 3.12, FastAPI, PyMuPDF (`pymupdf`), Pydantic, Gemini API |
| **CI** | `.github/workflows/ci.yml` | GitHub Actions (`mvnw test`, `pytest`, `npm run build`) |

---

## Running Locally

### Prerequisites
- Docker Desktop (for PostgreSQL 16)
- Java 21+
- Python 3.12+
- Node.js 22+
- A Gemini API key

### 1. Start PostgreSQL
```bash
cd backend
docker compose up -d
```
Starts PostgreSQL (`pgvector/pgvector:pg16`) on port `5433` (`claimdb`, user/password `claim`).

### 2. Start the AI Service (`http://localhost:8000`)
```bash
cd ai-service
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and set `GEMINI_API_KEY`:
```bash
uvicorn app.main:app --port 8000
```

### 3. Start the Spring Boot Backend (`http://localhost:8080`)
```bash
cd backend
./mvnw spring-boot:run        # Windows: .\mvnw.cmd spring-boot:run
```
Flyway automatically runs migrations `V1`–`V4` on startup.

### 4. Start the Web Frontend (`http://localhost:5173`)
```bash
cd web
npm ci
npm run dev
```
Vite proxies `/api` requests to `http://localhost:8080`. Open `http://localhost:5173`.

---

## Running Tests & Checks

```bash
# AI service (pytest)
cd ai-service
python -m pytest -q

# Backend (JUnit / Maven)
cd backend
./mvnw -B -ntp test           # Windows: .\mvnw.cmd -B -ntp test

# Web (type-check, production build, lint)
cd web
npm run build
npm run lint
```

---

## Environment Variables

### `ai-service/.env`
- `GEMINI_API_KEY` — Required for `/analyze-policy`
- `GEMINI_MODEL` — Primary model (default `gemini-3.5-flash-lite`)
- `GEMINI_FALLBACK_MODELS` — Comma-separated fallback models on rate limit/quota
- `LLM_MIN_INTERVAL_SECONDS` — Minimum delay between Gemini HTTP calls (default `6`)
- `LLM_CACHE_DIR` — Disk cache directory for LLM JSON responses (default `.llm_cache`; set empty to disable)
- `AI_SERVICE_API_KEY` — Optional shared secret checked via `X-API-Key` header

### `backend`
- `DB_URL`, `DB_USER`, `DB_PASSWORD` — PostgreSQL connection (defaults to `localhost:5433/claimdb`)
- `JWT_SECRET` — HMAC-SHA256 signing key (at least 32 bytes). If unset locally, an ephemeral random key is generated on startup
- `AI_SERVICE_URL` — URL of the Python AI service (default `http://localhost:8000`)
- `AI_SERVICE_API_KEY` — Optional shared secret sent as `X-API-Key` to the AI service
- `STORAGE_DIR` — Local PDF upload directory (default `./uploads`)

---

## Disclaimer

Claim Predictor provides estimates based on the rules extracted from your policy wording and confirmed by you. Actual claim settlements, pre-authorisations, and hospital final bills may differ.
