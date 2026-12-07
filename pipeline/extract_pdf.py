"""Step 1: PDF -> per-page text (pages.jsonl) + the PDF's own bookmarks (outline.json).

Usage:  python pipeline/extract_pdf.py my_book.pdf --out work/book1
Needs:  pip install pymupdf
Scanned books (pages are pictures) have no text layer: the script reports them so you can OCR first
(e.g. `ocrmypdf in.pdf out.pdf`) and run this step on the OCR'd file.
"""

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--out", required=True, help="work folder for this book, e.g. work/book1")
    args = ap.parse_args()

    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("PyMuPDF is not installed. Run:  pip install pymupdf", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(args.pdf)
    empty_pages: list[int] = []
    with (out / "pages.jsonl").open("w", encoding="utf-8") as fh:
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if len(text) < 40:
                empty_pages.append(i)
            fh.write(json.dumps({"page": i, "text": text}, ensure_ascii=False) + "\n")
    outline = [{"level": lvl, "title": title, "page": page} for lvl, title, page in doc.get_toc()]
    (out / "outline.json").write_text(json.dumps(outline, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"{doc.page_count} pages -> {out / 'pages.jsonl'}")
    print(f"{len(outline)} bookmarks -> {out / 'outline.json'}")
    if empty_pages:
        share = len(empty_pages) / doc.page_count
        print(f"WARNING: {len(empty_pages)} pages ({share:.0%}) have almost no text: {empty_pages[:20]}...")
        if share > 0.3:
            print("This looks like a scanned book. OCR it first (ocrmypdf), then re-run this step.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
