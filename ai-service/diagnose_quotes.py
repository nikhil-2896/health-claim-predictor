import sys

from app.clause_splitter import split_into_clauses
from app.llm import GeminiClient
from app.pdf_extract import clean_pages, extract_pages
from app.rule_extractor import _norm, extract_rules

sys.stdout.reconfigure(encoding="utf-8")

if len(sys.argv) < 2:
    sys.exit("usage: python diagnose_quotes.py <pdf>")

with open(sys.argv[1], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

clauses = split_into_clauses(pages)
client = GeminiClient()
client.api_key = ""  # cache only: an uncached batch is reported as an error and never calls the API
result = extract_rules(clauses, client)
by_index = {c["index"]: c for c in clauses}


def short(text, n):
    text = " ".join((text or "-").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def matched_prefix(quote, haystack):
    low, high = 0, len(quote)
    while low < high:
        mid = (low + high + 1) // 2
        if quote[:mid] in haystack:
            low = mid
        else:
            high = mid - 1
    return low


print(f"http_calls={client.http_calls} errors={len(result.errors)} rejected={len(result.rejected)}")

groups = {}
for rej in result.rejected:
    groups.setdefault(rej.rule.clause_index, []).append(rej)

for index, items in groups.items():
    rule = items[0].rule
    clause = by_index.get(index)
    haystack = _norm(clause["text"]) if clause else ""
    print(f"\nc{index}: {len(items)} rejected; first is {rule.rule_type} key={short(rule.key, 40)!r}")
    for number, quote in enumerate(rule.evidence, start=1):
        q = _norm(quote)
        if q in haystack:
            print(f"  quote {number}: ok ({len(q)} chars)")
            continue
        k = matched_prefix(q, haystack)
        print(f"  quote {number}: NOT verbatim, {k} of {len(q)} chars match, then diverges")
        print(f"     ...{q[max(0, k - 40):k]}  <<HERE>>  {q[k:k + 60]}")
    if clause:
        print(f"  clause text starts: {short(clause['text'], 520)!r}")