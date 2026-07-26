from __future__ import annotations

import re


def sanitize_failure(text: str, limit: int = 1000) -> str:
    text = re.sub(r"[A-Z]:\\[^\\s]+", "<abs-path>", text)
    text = re.sub(r"/home/[^\\s]+", "<home-path>", text)
    text = re.sub(r"sk-[A-Za-z0-9]{20,}", "<credential>", text)
    return text[:limit]
