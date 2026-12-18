import re

def split_into_chunks(text: str, size: int = 1000, overlap: int = 150):
    """Paragraph/sentence-aware chunking with character overlap."""
    # Break text into sentence-ish units, hard-splitting anything longer than `size`.
    units = []
    for para in re.split(r"\n{2,}", text):
        for s in re.split(r"(?<=[.!?])\s+", para.strip()):
            while len(s) > size:
                cut = s.rfind(" ", 0, size) or size
                units.append(s[:cut]); s = s[cut:].lstrip()
            if s:
                units.append(s)

    chunks, current = [], ""
    for u in units:
        if current and len(current) + len(u) + 1 > size:
            chunks.append(current.strip())
            tail = current[-overlap:]
            tail = tail[tail.find(" ") + 1:] if " " in tail else tail  # don't start mid-word
            current = tail
        current = f"{current} {u}".strip()
    if current.strip():
        chunks.append(current.strip())
    return chunks
