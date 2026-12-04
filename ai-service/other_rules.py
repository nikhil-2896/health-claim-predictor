import sys

from app.clause_splitter import split_into_clauses
from app.llm import GeminiClient
from app.pdf_extract import clean_pages, extract_pages
from app.rule_extractor import extract_rules

sys.stdout.reconfigure(encoding="utf-8")
with open(sys.argv[1], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

clauses = split_into_clauses(pages)
client = GeminiClient()
client.api_key = ""  # cache only: never calls the API
result = extract_rules(clauses, client)


def short(text, n):
    text = " ".join((text or "-").split())
    return text if len(text) <= n else text[: n - 1] + "…"


print(f"http_calls={client.http_calls} errors={len(result.errors)}")
others = [r for r in result.rules if r.condition == "OTHER"]
print(f"== {len(others)} rules with condition OTHER ==")
for r in others:
    print(f"c{r.clause_index} {r.rule_type[:8]} {short(r.key, 34)!r} | {short(r.condition_text, 70)}")