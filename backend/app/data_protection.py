import re
from typing import Tuple


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\b1[3-9]\d{9}\b")
ID_RE = re.compile(r"\b\d{17}[\dXx]\b")


def detect_sensitive_content(content: str) -> Tuple[bool, list[str]]:
    tags: list[str] = []
    if EMAIL_RE.search(content):
        tags.append("email")
    if PHONE_RE.search(content):
        tags.append("phone")
    if ID_RE.search(content):
        tags.append("cn_id")
    return len(tags) > 0, tags


def mask_sensitive_content(content: str) -> str:
    content = EMAIL_RE.sub("***@***", content)
    content = PHONE_RE.sub("***********", content)
    content = ID_RE.sub("******************", content)
    return content
