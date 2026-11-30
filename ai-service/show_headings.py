import sys

from app.pdf_extract import clean_pages, extract_pages

sys.stdout.reconfigure(encoding="utf-8")

with open(sys.argv[1], "rb") as f:
    pages = clean_pages(extract_pages(f.read()))

first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
last = int(sys.argv[3]) if len(sys.argv) > 3 else len(pages)

for number in range(first, min(last, len(pages)) + 1):
    print(f"--- page {number} ---")
    for line in pages[number - 1].splitlines():
        words = line.split()
        if not 1 <= len(words) <= 9 or len(line) > 70:
            continue
        if not line[0].isupper():  # headings start with a capital letter
            continue
        if line.endswith((".", ",", ";")):  # sentence fragments and list items
            continue
        print(line)
        