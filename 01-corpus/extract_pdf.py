import os
from pathlib import Path
from pypdf import PdfReader

BASE_DIR = Path(r"D:\gr_enquetes\01-corpus")
PDF_DIR = BASE_DIR / "pdf"
TEXT_DIR = BASE_DIR / "text"

TEXT_DIR.mkdir(exist_ok=True, parents=True)

def pdf_to_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    parts = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        parts.append(txt)
    return "\n\n".join(parts)

def main():
    for pdf in PDF_DIR.glob("*.pdf"):
        out = TEXT_DIR / (pdf.stem + ".txt")
        print(f"PDF -> TXT : {pdf.name} -> {out.name}")
        text = pdf_to_text(pdf)
        out.write_text(text, encoding="utf-8")

if __name__ == "__main__":
    main()