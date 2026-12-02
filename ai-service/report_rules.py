import sys
from collections import Counter

from app.clause_splitter import split_into_clauses
from app.llm import GeminiClient
from app.pdf_extract import clean_pages, extract_pages
from app.rule_extractor import extract_rules

sys.stdout.reconfigure(encoding="utf-8")

USAGE = "usage: python report_rules.py <pdf> [first-last ...]   e.g. python report_rules.py policy2.pdf 146-158 139-139"
if len(sys.argv) < 2:
    sys.exit(USAGE)

ranges: list[tuple[int, int]] = []
try:
    for arg in sys.argv[2:]:
        start, _, end = arg.partition("-")
        ranges.append((int(start), int(end or start)))
except ValueError:
    sys.exit(USAGE)

with open(sys.argv[1], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

clauses = split_into_clauses(pages)
client = GeminiClient()
client.api_key = ""  # cache only: an uncached batch is reported as an error and never calls the API
result = extract_rules(clauses, client)


def short(text, n):
    text = " ".join((text or "-").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def line(r):
    value = "-" if r.value is None else f"{r.value:g}"
    flag = "  [REVIEW]" if r.needs_review else ""
    return f"{r.rule_type} | {value} {r.unit} | {r.condition} | {short(r.key, 50)}{flag}"


if ranges:
    # window mode: the clauses I ask about, with the rules each one produced
    for first, last in ranges:
        for c in clauses:
            if first <= c["index"] <= last:
                mine = [r for r in result.rules if r.clause_index == c["index"]]
                print(f"c{c['index']} p{c['page']} label={c['label']} rules={len(mine)} | {short(c['text'], 80)!r}")
                for r in mine[:6]:
                    print(f"      {line(r)}")
                if len(mine) > 6:
                    print(f"      ... and {len(mine) - 6} more")
    sys.exit(0)

flagged = sum(r.needs_review for r in result.rules)
print(
    f"clauses={len(clauses)} sent={result.clauses_sent} batches={result.batches} "
    f"cache_hits={client.cache_hits} http_calls={client.http_calls} rules={len(result.rules)} "
    f"flagged={flagged} rejected={len(result.rejected)} errors={len(result.errors)}"
)
print("by type:", dict(Counter(r.rule_type for r in result.rules)))
print("by condition:", dict(Counter(r.condition for r in result.rules)))
for error in result.errors[:5]:
    print("ERROR:", short(error, 160))

print("\n== money rules ==")
for r in result.rules:
    if r.rule_type in {"COPAY", "ROOM_RENT_CAP", "INITIAL_WAITING", "PRE_EXISTING_WAITING"}:
        print(f"c{r.clause_index} {line(r)}")

sublimits = [r for r in result.rules if r.rule_type == "SUBLIMIT"]
print(f"\n== sub-limits ({len(sublimits)}, first 10) ==")
for r in sublimits[:10]:
    print(f"c{r.clause_index} {line(r)}")

per_clause = Counter(
    (r.clause_index, r.rule_type) for r in result.rules if r.rule_type in {"SPECIFIC_WAITING", "EXCLUSION"}
)
cells = [f"c{idx}:{kind[:4]}x{n}" for (idx, kind), n in sorted(per_clause.items())]
print("\n== waiting and exclusion rules per clause ==")
for i in range(0, len(cells), 8):
    print("  ".join(cells[i : i + 8]))

print("\n== why rules were flagged ==")
for reason, n in Counter(short(r.review_reason, 70) for r in result.rules if r.needs_review).most_common(8):
    print(f"{n:3d}  {reason}")

print(f"\n== rejected by the evidence check ({len(result.rejected)}, first 10) ==")
for rej in result.rejected[:10]:
    print(f"c{rej.rule.clause_index} {rej.rule.rule_type} key={short(rej.rule.key, 40)!r} | {short(rej.reason, 60)}")