"""Extract text from PDFs and save page-aware chunks as JSONL.

Run from the project root:
    python data_prep/load_pdfs.py path/to/book.pdf --cls 9 --subject "Computer Science"
    python data_prep/load_pdfs.py --classes 9 10
"""
import argparse
import json
import re
from pathlib import Path

import pymupdf

MAX_CHARS = 1200
CHUNK_OVERLAP = 200
ROMAN = r"(?:IX|X|XI|XII)"


def subject_from_name(stem):
    """'Computer Science IX' -> 'Computer Science', 'Physics 10' -> 'Physics'."""
    subject = re.sub(rf"\s+(?:{ROMAN}|\d{{1,2}})$", "", stem.strip(), flags=re.I)
    return subject.strip()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def split_text(text):
    """Split extracted page text into overlapping, word-boundary chunks."""
    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + MAX_CHARS, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break

        next_start = max(end - CHUNK_OVERLAP, start + 1)
        next_space = text.find(" ", next_start)
        if next_space == -1:
            break
        start = next_space + 1

    return chunks


def build_chunks(pdf_path, cls, subject):
    """Extract page-aware text chunks from one PDF."""
    pdf_path = Path(pdf_path)
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    chunks = []
    with pymupdf.open(str(pdf_path)) as document:
        for page_number, page in enumerate(document, start=1):
            for text in split_text(page.get_text()):
                chunks.append(
                    {
                        "class": str(cls),
                        "subject": subject,
                        "source": pdf_path.name,
                        "page": page_number,
                        "text": text,
                    }
                )
    return chunks


def save_chunks(chunks, out_file):
    with out_file.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")


def process_pdf(pdf_path, cls, subject, out_dir):
    chunks = build_chunks(pdf_path, cls, subject)
    if not chunks:
        print(f"[WARN] {pdf_path.name}: no extractable text found")
        return 0

    out_file = out_dir / f"{cls}_{slug(subject)}.jsonl"
    save_chunks(chunks, out_file)
    print(f"[OK]   Class {cls} | {subject:<25} {len(chunks):>4} chunks -> {out_file}")
    return len(chunks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="?", help="process one PDF instead of a class folder")
    parser.add_argument("--cls", help="class for a single PDF, for example 9")
    parser.add_argument("--subject", help="subject for a single PDF")
    parser.add_argument("--raw", default="data/raw", help="folder containing Class_* folders")
    parser.add_argument("--out", default="data/chunks", help="output folder for JSONL files")
    parser.add_argument("--classes", nargs="*", help="batch classes to process, for example: 9 10")
    args = parser.parse_args()

    if args.pdf and (not args.cls or not args.subject):
        parser.error("single-PDF mode requires both --cls and --subject")
    if not args.pdf and (args.cls or args.subject):
        parser.error("--cls and --subject can only be used with a single PDF")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.pdf:
        total = process_pdf(Path(args.pdf), args.cls, args.subject, out_dir)
        print(f"Total: {total} chunks")
        return

    total = 0
    for folder in sorted(Path(args.raw).glob("Class_*")):
        cls = folder.name.split("_", 1)[1]
        if args.classes and cls not in args.classes:
            continue
        for pdf_path in sorted(folder.glob("*.pdf")):
            subject = subject_from_name(pdf_path.stem)
            try:
                total += process_pdf(pdf_path, cls, subject, out_dir)
            except (pymupdf.FileDataError, OSError) as exc:
                print(f"[SKIP] {pdf_path.name}: {exc}")

    print(f"Total: {total} chunks")


if __name__ == "__main__":
    main()
