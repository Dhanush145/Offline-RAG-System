
import re


def split_text_into_chunks(
    pages: list[dict],
    chunk_size: int = 800,
    overlap: int = 150
) -> list[dict]:
    """
    Split extracted document pages into overlapping chunks.

    Each chunk preserves its source page number.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    chunks = []

    for page_data in pages:

        text = page_data["text"].strip()
        page_number = page_data.get("page")

        if not text:
            continue

        # Normalize unnecessary whitespace
        text = re.sub(r"\s+", " ", text)

        start = 0

        while start < len(text):

            end = min(start + chunk_size, len(text))

            # Prefer ending at a word boundary
            if end < len(text):
                boundary = text.rfind(" ", start, end)

                if boundary > start:
                    end = boundary

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": len(chunks),
                    "page": page_number,
                    "text": chunk_text,
                    "start_char": start,
                    "end_char": end
                })

            if end >= len(text):
                break

            start = max(start + 1, end - overlap)

    return chunks
