"""Textbook PDF ko section-wise chunks mein tor kar JSONL banata hai.

Install:  pip install pymupdf
Chalane ka tareeqa (project root se):
    python data_prep/load_pdfs.py data/raw/9_computer.pdf --cls 9 --subject "Computer Science"

Note: pypdf is Sindh board ki PDFs par kuch pages ka text ghalat (dohra) deta hai,
isliye yahan PyMuPDF use kiya hai.

Is version mein kya badla:
  * chunk_id mein class shamil (alag classes ki same-naam PDFs takrayen nahi)
  * chunk ke page_start/page_end dono (pdf_page = shuru, pdf_page_end = aakhir)
  * chhapa hua page number upar YA neeche se; andaza ab har book ke apne offset se
  * line-end ki hyphenation jurti hai ("compu-" + "ter" -> "computer")
  * sentence split: . ? ! aur ۔ par, "Fig." / "e.g." jaisi abbreviations par nahi
  * embed_text: section ka title + chunk (embedding ke liye), text saaf rehta hai
  * khali sections (contents page ki headings) nikal di jati hain
  * fallback mein bhi Unit/Chapter/Lesson se chapter number
  * watermark (www.taleem360.com, Sindh Textbook Board...) aur running headers khud-ba-khud hatte hain
  * scanned PDF (300 chars/page se kam text) ab chunk nahi hoti, [SKIP] hoti hai
"""
import argparse
import bisect
import json
import re
from collections import Counter
from pathlib import Path

import pymupdf  # pip install pymupdf

HEAD_INLINE = re.compile(r"^(\d{1,2})\.(\d{1,2})\s+([A-Z][A-Z0-9 &,/()'\-]{4,})$")
HEAD_NUM = re.compile(r"^(\d{1,2})\.(\d{1,2})$")
CHAP_LINE = re.compile(r"^(?:UNIT|CHAPTER|LESSON)\s+(\d{1,2})\b", re.I)
LIGATURES = {"\uf001": "fi", "\uf002": "fl", "\u00a0": " ", "Ÿ": "-"}
SENT_END = re.compile(r"[.?!۔]\s")
ABBREV = {"fig", "figs", "e.g", "i.e", "etc", "eq", "eqs", "no", "vs", "dr", "mr",
          "approx", "ref", "sec"}
CHUNK_SIZE, OVERLAP, MIN_CHARS = 900, 150, 30
NOISE_ANYWHERE, NOISE_EDGE = 0.30, 0.03   # watermark / running header ki hadd (pages ka hissa)
MIN_CHARS_PER_PAGE = 300                  # isse kam = scanned PDF, OCR chahiye
PAGE_OFFSET = 6   # sirf tab jab poori book mein koi chhapa hua page number na mile


def clean_line(line: str) -> str:
    for a, b in LIGATURES.items():
        line = line.replace(a, b)
    return re.sub(r"\s+", " ", line).strip()


def merge_hyphens(items):
    """(page, printed, line) ki list. Line ke aakhir ka 'compu-' agli line ke pehle lafz se jorta hai."""
    out = []
    for p, pr, l in items:
        if (out and len(out[-1][2]) > 1 and out[-1][2].endswith("-")
                and out[-1][2][-2].isalpha() and l[:1].islower()):
            prev = out.pop()
            first, _, rest = l.partition(" ")
            out.append((prev[0], prev[1], prev[2][:-1] + first))
            if rest:
                out.append((p, pr, rest))
        else:
            out.append((p, pr, l))
    return out


def _is_abbrev(text: str, p: int) -> bool:
    """text[p] ek '.' hai: kya ye 'Fig.' / 'e.g.' / 'A.' jaisi abbreviation ka hissa hai?"""
    if text[p] != ".":
        return False
    s = text.rfind(" ", 0, p) + 1
    tok = text[s:p].lower()
    return tok in ABBREV or (len(tok) == 1 and tok.isalpha())


def split_spans(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP):
    """Chunks ke (start, end) character offsets lautata hai."""
    spans, start, n = [], 0, len(text)
    while start < n:
        end = min(start + size, n)
        if end < n:
            cut = None
            for m in SENT_END.finditer(text, start, end):
                if m.end() > start + size // 2 and not _is_abbrev(text, m.start()):
                    cut = m.end()          # window ka aakhri sahi sentence-end
            if cut:
                end = cut
        raw = text[start:end]
        piece = raw.strip()
        if len(piece) >= MIN_CHARS:
            s = start + (len(raw) - len(raw.lstrip()))
            spans.append((s, s + len(piece)))
        if end >= n:
            break
        start = max(end - overlap, start + 1)
        nxt = text.find(" ", start, end)
        if nxt != -1:
            start = nxt + 1
    return spans


def page_number(lines, page_no):
    """Chhapa hua page number upar ya neeche se. (number, baqi lines) lautata hai."""
    for idx in (0, -1):
        if lines and lines[idx].isdigit() and len(lines[idx]) <= 4 and int(lines[idx]) <= page_no:
            rest = lines[1:] if idx == 0 else lines[:-1]
            return int(lines[idx]), rest
    return None, lines


def fallback_sections(everything):
    """Headings na milen to Unit/Chapter/Lesson N se chapter bante hain, warna chapter 0."""
    cur = {"id": "0.0", "chapter": 0, "section": "General", "text": []}
    secs = [cur]
    for p, pr, l in everything:
        m = CHAP_LINE.match(l)
        if m and len(l) < 80:
            sid = f"{int(m.group(1))}.0"
            if cur["id"] != sid:           # running header par naya section na banao
                cur = {"id": sid, "chapter": int(m.group(1)), "section": l.title(), "text": []}
                secs.append(cur)
        cur["text"].append((p, pr, l))
    return [s for s in secs if s["text"]]


def _norm(line: str) -> str:
    return re.sub(r"\d+", "#", line.lower())


def find_noise(pages):
    """Watermark aur running header/footer pehchanta hai (digits ko nazar-andaz kar ke):
    jo chhoti line 30% se zyada pages par aaye, ya page ke upar/neeche 3% se zyada pages par."""
    n = len(pages)
    anywhere, edge = Counter(), Counter()
    for _, lines in pages:
        anywhere.update({_norm(l) for l in lines if len(l) < 80})
        edge.update({_norm(l) for l in lines[:2] + lines[-2:] if len(l) < 80})
    noisy = {k for k, c in anywhere.items() if c >= max(3, NOISE_ANYWHERE * n)}
    noisy |= {k for k, c in edge.items() if c >= max(4, NOISE_EDGE * n)}
    return {k for k in noisy if re.search(r"[^\W\d_]", k)}   # sirf wo jin mein koi harf ho


def extract_sections(pdf_path: Path):
    doc = pymupdf.open(str(pdf_path))
    pages = []
    for page_no, page in enumerate(doc, start=1):
        lines = [clean_line(l) for l in page.get_text().splitlines()]
        pages.append((page_no, [l for l in lines if l]))
    noisy = find_noise(pages)
    pages = [(p, [l for l in lines if _norm(l) not in noisy]) for p, lines in pages]
    chars = sum(len(l) for _, lines in pages for l in lines)
    if not pages or chars / len(pages) < MIN_CHARS_PER_PAGE:
        return [], PAGE_OFFSET    # PDF scanned/tasveer wali hai: OCR chahiye, build_all isay [SKIP] karega

    sections, current = [], None
    everything = []   # agar koi heading na mile to poori book isi se banegi
    offsets = []      # (pdf page - chhapa hua page), jahan dono maloom hon
    for page_no, lines in pages:
        printed, lines = page_number(lines, page_no)
        if printed:
            offsets.append(page_no - printed)
        i = 0
        while i < len(lines):
            line, head = lines[i], None
            m = HEAD_INLINE.match(line)
            if m:
                head = (m.group(1), m.group(2), m.group(3))
            elif HEAD_NUM.match(line) and i + 1 < len(lines) and re.fullmatch(r"[A-Z][A-Z0-9 &,/()'\-]{4,}", lines[i + 1]):
                a, b = line.split(".")
                head = (a, b, lines[i + 1])
                i += 1
            if head:
                sid = f"{head[0]}.{head[1]}"
                if not (current and current["id"] == sid):   # running header ko na dohrao
                    current = {"id": sid, "chapter": int(head[0]),
                               "section": f"{sid} {head[2].title()}", "text": []}
                    sections.append(current)
            elif current is not None:
                current["text"].append((page_no, printed, line))
            everything.append((page_no, printed, line))
            i += 1
    offset = Counter(offsets).most_common(1)[0][0] if offsets else PAGE_OFFSET
    sections = [s for s in sections if s["text"]]    # contents page ki khali headings
    # Fallback: agar headings bohat kam mili hon ya book ka bara hissa unke bahar reh gaya
    total = sum(len(l) for _, _, l in everything)
    covered = sum(len(l) for sec in sections for _, _, l in sec["text"])
    if everything and (len(sections) < 3 or covered < 0.6 * total):
        sections = fallback_sections(everything)
    return sections, offset


def _word_at(words, starts, char_i):
    return words[max(bisect.bisect_right(starts, char_i) - 1, 0)]


def build_chunks(pdf_path: Path, cls: str, subject: str):
    sections, offset = extract_sections(pdf_path)
    base = re.sub(r"[^A-Za-z0-9]+", "_", f"{cls}_{pdf_path.stem}").strip("_")
    out, n = [], 0
    for sec in sections:
        items = merge_hyphens(sec["text"])
        # har lafz ko uske page ke saath rakho, taake chunk ke page pata chalein
        words = [(p, pr, w) for p, pr, l in items for w in l.split()]
        if not words:
            continue
        full = " ".join(w for _, _, w in words)
        starts, pos = [], 0
        for _, _, w in words:
            starts.append(pos)
            pos += len(w) + 1
        for s, e in split_spans(full):
            p0, pr0, _ = _word_at(words, starts, s)
            p1, pr1, _ = _word_at(words, starts, e - 1)
            text = full[s:e]
            n += 1
            generic = sec["chapter"] == 0 and sec["section"] == "General"
            out.append({
                "text": text,
                "embed_text": text if generic else f"{sec['section']}\n{text}",
                "class": cls, "subject": subject,
                "chapter": sec["chapter"], "section": sec["section"],
                "pdf_page": p0, "pdf_page_end": p1,
                "printed_page": pr0 if pr0 else max(p0 - offset, 1),
                "printed_page_end": pr1 if pr1 else max(p1 - offset, 1),
                "page_source": "printed" if (pr0 and pr1) else "guessed",
                "source": pdf_path.name,
                "chunk_id": f"{base}-{n:04d}",
            })
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--cls", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--out", default="data/chunks")
    args = ap.parse_args()

    pdf = Path(args.pdf)
    chunks = build_chunks(pdf, args.cls, args.subject)
    Path(args.out).mkdir(parents=True, exist_ok=True)
    out_file = Path(args.out) / f"{args.cls}_{pdf.stem}.jsonl"
    with out_file.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(chunks)} chunks -> {out_file}")