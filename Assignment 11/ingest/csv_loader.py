import pandas as pd
from config import CSV_ROWS_PER_CHUNK


def load_csv(filepath: str) -> list[dict]:
    """Returns a list of {text, metadata}. Each chunk covers CSV_ROWS_PER_CHUNK rows,
    rendered as 'column: value' pairs so the LLM can reason about individual records."""
    df = pd.read_csv(filepath, dtype=str, keep_default_na=False)
    columns = list(df.columns)
    out = []

    rows = df.to_dict(orient="records")
    batch = CSV_ROWS_PER_CHUNK
    for start in range(0, len(rows), batch):
        group = rows[start:start + batch]
        lines = []
        for row in group:
            line = " | ".join(f"{col}: {row.get(col, '')}" for col in columns)
            lines.append(line)
        text = "\n".join(lines)
        out.append({
            "text": text,
            "metadata": {"row_start": start + 1, "row_end": start + len(group)},
        })
    return out
