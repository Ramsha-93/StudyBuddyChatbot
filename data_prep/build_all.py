"""data/raw/Class_9, Class_10 ... ki saari PDFs ko aik saath chunks mein badalta hai.

Chalane ka tareeqa (project root se):
    python data_prep/build_all.py                 # saari classes
    python data_prep/build_all.py --classes 9 10  # sirf 9 aur 10
Har PDF ke liye data/chunks/<class>_<subject>.jsonl ban jati hai.
"""
import argparse
import json
import re
from pathlib import Path

from load_pdfs import build_chunks

ROMAN = r"(?:IX|X|XI|XII)"


def subject_from_name(stem: str) -> str:
    """'Computer Science IX' -> 'Computer Science', 'Physics 10' -> 'Physics'."""
    s = re.sub(rf"\s+(?:{ROMAN}|\d{{1,2}})$", "", stem.strip(), flags=re.I)
    return s.strip()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/chunks")
    ap.add_argument("--classes", nargs="*", help="jaise: 9 10")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    for folder in sorted(Path(args.raw).glob("Class_*")):
        cls = folder.name.split("_", 1)[1]
        if args.classes and cls not in args.classes:
            continue
        for pdf in sorted(folder.glob("*.pdf")):
            subject = subject_from_name(pdf.stem)
            try:
                chunks = build_chunks(pdf, cls, subject)
            except Exception as e:          # kharab PDF poore run ko na roke
                print(f"[SKIP] {pdf.name}: {e}")
                continue
            if not chunks:
                print(f"[SKIP] {pdf.name}: text nahi mila (PDF scanned/tasveer wali hai, OCR chahiye). Is book ko chhor do.")
                continue
            out_file = out_dir / f"{cls}_{slug(subject)}.jsonl"
            with out_file.open("w", encoding="utf-8") as f:
                for c in chunks:
                    f.write(json.dumps(c, ensure_ascii=False) + "\n")
            total += len(chunks)
            print(f"[OK]   Class {cls} | {subject:<25} {len(chunks):>4} chunks -> {out_file}")
    print(f"Total: {total} chunks")