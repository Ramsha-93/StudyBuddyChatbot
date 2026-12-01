"""data/chunks ki jsonl files ka khulasa dikhata hai (har book ke chunks aur aik namoona).

Chalane ka tareeqa (project root se):
    python data_prep/check_chunks.py
"""
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="backslashreplace")

total = 0
required_fields = {"chunk_id", "text", "pdf_page", "section", "chapter", "printed_page"}
for f in sorted(Path("data/chunks").glob("*.jsonl")):
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rows:
        print(f"[KHALI] {f.name}")
        continue
    invalid_rows = []
    for line_no, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            invalid_rows.append(f"line {line_no}: expected a JSON object")
            continue
        missing = required_fields - row.keys()
        wrong_types = [
            field for field, expected in (("chunk_id", str), ("text", str), ("section", str))
            if field in row and not isinstance(row[field], expected)
        ]
        if missing or wrong_types:
            details = []
            if missing:
                details.append(f"missing fields: {', '.join(sorted(missing))}")
            if wrong_types:
                details.append(f"wrong types: {', '.join(wrong_types)}")
            invalid_rows.append(f"line {line_no}: {'; '.join(details)}")
    if invalid_rows:
        print(f"\n[FORMAT ERROR] {f.name}")
        for issue in invalid_rows:
            print(f"  {issue}")
        continue
    total += len(rows)
    ids_ok = len({r["chunk_id"] for r in rows}) == len(rows)
    avg = sum(len(r["text"]) for r in rows) // len(rows)
    mid = rows[len(rows) // 2]
    print(f"\n=== {f.name} ===")
    print(f"chunks: {len(rows)} | avg length: {avg} | ids unique: {ids_ok}")
    print(f"pages: {rows[0]['pdf_page']} -> {rows[-1]['pdf_page']} | sections: {len({r['section'] for r in rows})}")
    print(f"namoona (chapter {mid['chapter']}, {mid['section']}, page {mid['printed_page']}):")
    print("   ", mid["text"][:250].replace("\n", " "))
print(f"\nTOTAL: {total} chunks")