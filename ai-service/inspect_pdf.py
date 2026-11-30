import sys

from app.clause_splitter import split_into_clauses
from app.pdf_extract import clean_pages, extract_pages, find_scanned_pages

sys.stdout.reconfigure(encoding="utf-8")

# usage: python inspect_pdf.py <pdf> [end]  |  <pdf> <start> <end>  [--full]
args = [a for a in sys.argv[2:] if a != "--full"]
full = "--full" in sys.argv[2:]
numbers = [int(a) for a in args]
if not numbers:
    start, end = 1, 30
elif len(numbers) == 1:
    start, end = 1, numbers[0]
else:
    start, end = numbers[0], numbers[1]

with open(sys.argv[1], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

clauses = split_into_clauses(pages)
print(f"pages={len(pages)} clauses={len(clauses)} scanned_pages={find_scanned_pages(pages)}")
for c in clauses:
    if start <= c["index"] <= end:
        text = c["text"] if full else c["text"][:90]
        print(f"[{c['index']}] p{c['page']} sec={c['section']!r} label={c['label']}: {text!r}")