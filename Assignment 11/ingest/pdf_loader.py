from pypdf import PdfReader


def load_pdf(filepath: str) -> list[dict]:
    """Returns a list of {text, metadata} per page."""
    reader = PdfReader(filepath)
    out = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            out.append({"text": text, "metadata": {"page": i + 1}})
    return out
