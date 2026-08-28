import os
import zipfile
import tempfile
from bs4 import BeautifulSoup


def _parse_html_file(path: str) -> dict | None:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    # Confluence HTML export pages typically have title in <title> or <h1 id="title-heading">
    title_tag = soup.find("h1") or soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else os.path.basename(path)

    # remove nav/footer/style/script clutter common in Confluence exports
    for tag in soup.find_all(["script", "style", "nav", "footer"]):
        tag.decompose()
    for tag in soup.find_all(class_=["breadcrumbs", "page-metadata", "footer"]):
        tag.decompose()

    body = soup.find(id="main-content") or soup.find("body") or soup
    text = body.get_text(separator="\n", strip=True)
    if not text:
        return None
    return {"text": text, "metadata": {"page_title": title, "source_file": os.path.basename(path)}}


def load_confluence_export(filepath: str) -> list[dict]:
    """Accepts a single .html/.htm file, or a .zip Confluence space export
    (Space Tools -> Content Tools -> Export -> HTML). Returns list of {text, metadata}."""
    ext = os.path.splitext(filepath)[1].lower()
    results = []

    if ext in (".html", ".htm"):
        parsed = _parse_html_file(filepath)
        if parsed:
            results.append(parsed)
        return results

    if ext == ".zip":
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(filepath, "r") as z:
                z.extractall(tmp)
            for root, _, files in os.walk(tmp):
                for fn in files:
                    if fn.lower().endswith((".html", ".htm")):
                        parsed = _parse_html_file(os.path.join(root, fn))
                        if parsed:
                            results.append(parsed)
        return results

    raise ValueError(f"Unsupported Confluence export format: {ext} (use .html or .zip)")
