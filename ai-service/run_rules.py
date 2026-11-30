import sys
from collections import Counter

from app.clause_splitter import split_into_clauses
from app.llm import GeminiClient
from app.pdf_extract import clean_pages, extract_pages
from app.rule_extractor import extract_rules, is_relevant, make_batches

sys.stdout.reconfigure(encoding="utf-8")

USAGE = "usage: python run_rules.py <pdf> [summary|rejected|review|all]   or   python run_rules.py <pdf> --dry"
flags = {a for a in sys.argv[1:] if a.startswith("--")}
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(USAGE)
mode = args[1] if len(args) > 1 else "summary"
if mode not in ("summary", "rejected", "review", "all"):
    sys.exit(USAGE)

with open(args[0], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

clauses = split_into_clauses(pages)
by_index = {c["index"]: c for c in clauses}

if "--dry" in flags:
    # No API call: shows exactly which clauses would be sent to the model.
    relevant = [c for c in clauses if is_relevant(c)]
    print(f"clauses={len(clauses)} would_send={len(relevant)} batches={len(make_batches(relevant))}")
    for section, count in Counter(c["section"] for c in relevant).items():
        print(f"  {count:3d} clauses from section {section!r}")
    for c in relevant[:80]:
        print(f"[{c['index']}] p{c['page']} label={c['label']}: {c['text'][:70]!r}")
    if len(relevant) > 80:
        print(f"... {len(relevant) - 80} more")
    sys.exit(0)

client = GeminiClient()
result = extract_rules(clauses, client)

print(
    f"model={client.model} clauses={len(clauses)} sent={result.clauses_sent} batches={result.batches} "
    f"http_calls={client.http_calls} cache_hits={client.cache_hits} "
    f"rules={len(result.rules)} rejected={len(result.rejected)} errors={len(result.errors)}"
)
print("rules by type:", dict(Counter(r.rule_type for r in result.rules)))
print("rules by condition:", dict(Counter(r.condition for r in result.rules)))


def show_rule(r):
    flag = f"  REVIEW({r.review_reason})" if r.needs_review else ""
    print(
        f"clause {r.clause_index} | {r.rule_type} key={r.key} value={r.value} {r.unit} "
        f"cond={r.condition} conf={r.confidence}{flag}"
    )
    print(f"    evidence: {' || '.join(r.evidence)[:300]!r}")


if mode == "all":
    for r in result.rules:
        show_rule(r)
elif mode == "review":
    for r in result.rules:
        if r.needs_review:
            show_rule(r)
elif mode == "rejected":
    for rej in result.rejected:
        rule = rej.rule
        print(f"REJECTED ({rej.reason}) clause {rule.clause_index} | {rule.rule_type} key={rule.key!r} value={rule.value}")
        print(f"    evidence: {' || '.join(rule.evidence)[:500]!r}")
    if result.rejected:
        first = result.rejected[0].rule.clause_index
        clause = by_index.get(first)
        if clause:
            print(f"\n--- full text of clause {first} (section={clause['section']!r}) ---")
            print(clause["text"][:2000])

for error in result.errors:
    print(f"ERROR: {error}")