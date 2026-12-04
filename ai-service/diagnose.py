import sys

from app.clause_splitter import split_into_clauses
from app.llm import GeminiClient
from app.pdf_extract import clean_pages, extract_pages
from app.rule_extractor import _norm, extract_rules, is_relevant

sys.stdout.reconfigure(encoding="utf-8")

USAGE = "usage: python diagnose.py <pdf> [first-last]   e.g. python diagnose.py policy2.pdf 144-172"
if len(sys.argv) < 2:
    sys.exit(USAGE)

window = None
if len(sys.argv) > 2:
    try:
        first, _, last = sys.argv[2].partition("-")
        window = (int(first), int(last or first))
    except ValueError:
        sys.exit(USAGE)

with open(sys.argv[1], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

clauses = split_into_clauses(pages)
client = GeminiClient()
client.api_key = ""  # cache only: an uncached batch is reported as an error and never calls the API
result = extract_rules(clauses, client)
normalized = {c["index"]: _norm(c["text"]) for c in clauses}


def short(text, n):
    text = " ".join((text or "-").split())
    return text if len(text) <= n else text[: n - 1] + "…"


print(
    f"clauses={len(clauses)} rules={len(result.rules)} rejected={len(result.rejected)} "
    f"errors={len(result.errors)} http_calls={client.http_calls}"
)

print("\n== rejected rules: where do their quotes really live? ==")
for rej in result.rejected:
    rule = rej.rule
    own = normalized.get(rule.clause_index, "")
    notes = []
    for quote in rule.evidence:
        q = _norm(quote)
        if not q:
            notes.append("empty")
        elif q in own:
            notes.append("ok")
        else:
            elsewhere = [i for i, text in normalized.items() if q in text][:3]
            notes.append(f"in clause {elsewhere}" if elsewhere else "NOT FOUND ANYWHERE")
    print(f"c{rule.clause_index} {rule.rule_type[:8]} key={short(rule.key, 32)!r} | quotes: {', '.join(notes)}")

if window:
    print(f"\n== clauses {window[0]}-{window[1]} ==")
    rules_per = {}
    for r in result.rules:
        rules_per[r.clause_index] = rules_per.get(r.clause_index, 0) + 1
    rejected_per = {}
    for rej in result.rejected:
        rejected_per[rej.rule.clause_index] = rejected_per.get(rej.rule.clause_index, 0) + 1
    for c in clauses:
        if window[0] <= c["index"] <= window[1]:
            sent = "sent" if is_relevant(c) else "skip"
            print(
                f"c{c['index']:<4} {sent} {str(c['label'])[:8]:<8} "
                f"rules={rules_per.get(c['index'], 0):<2} rej={rejected_per.get(c['index'], 0):<2} "
                f"| sec={short(c['section'], 14)!r} | {short(c['text'], 60)!r}"
            )