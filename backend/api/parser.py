from pathlib import Path


def _extract_pdf_with_pdfplumber(path: Path) -> str:
    import pdfplumber

    pages_text = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            try:
                text = page.extract_text() or ""
                if not text.strip():
                    words = page.extract_words() or []
                    text = " ".join(w.get("text", "") for w in words)
                if text.strip():
                    pages_text.append(text.strip())
            except Exception:  # noqa: BLE001
                continue
    return "\n".join(pages_text).strip()


def _extract_pdf_with_pypdfium2(path: Path) -> str:
    import pypdfium2 as pdfium

    pages_text = []
    pdf = pdfium.PdfDocument(str(path))
    try:
        for page in pdf:
            textpage = page.get_textpage()
            try:
                text = textpage.get_text_range() or ""
                if text.strip():
                    pages_text.append(text.strip())
            finally:
                textpage.close()
                page.close()
    finally:
        pdf.close()
    return "\n".join(pages_text).strip()


def _extract_docx_text(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))
    parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    seen = set(parts)

    for table in doc.tables:
        for row in table.rows:
            row_text = " ".join(cell.text.strip() for cell in row.cells if cell.text and cell.text.strip())
            if row_text and row_text not in seen:
                parts.append(row_text)
                seen.add(row_text)

    # Word resume templates often place contact details or sections inside textboxes/shapes.
    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for txbx in doc.element.body.iter(f"{w_ns}txbxContent"):
        for para in txbx.iter(f"{w_ns}p"):
            txt = "".join(t.text or "" for t in para.iter(f"{w_ns}t")).strip()
            if txt and txt not in seen:
                parts.append(txt)
                seen.add(txt)

    for section in doc.sections:
        for container in (section.header, section.footer):
            for p in container.paragraphs:
                txt = p.text.strip()
                if txt and txt not in seen:
                    parts.append(txt)
                    seen.add(txt)

    return "\n".join(parts).strip()


def extract_resume_text(path: Path, ext: str) -> str:
    if ext == ".pdf":
        text = ""
        try:
            text = _extract_pdf_with_pdfplumber(path)
        except Exception:  # noqa: BLE001
            text = ""
        if len(text.strip()) < 20:
            fallback = _extract_pdf_with_pypdfium2(path)
            if len(fallback.strip()) > len(text.strip()):
                text = fallback
        return text.strip()
    if ext == ".docx":
        return _extract_docx_text(path)
    return path.read_text(encoding="utf-8", errors="ignore").strip()
