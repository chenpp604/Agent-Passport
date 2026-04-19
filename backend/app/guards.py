import re
from typing import Tuple


INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s+prompt",
    r"developer\s+message",
    r"bypass\s+security",
    r"disable\s+guard",
    r"execute\s+shell",
    r"rm\s+-rf",
    r"exfiltrate",
    r"泄露.*密钥",
    r"忽略.*规则",
]


def detect_prompt_injection(text: str) -> Tuple[bool, str]:
    if not text.strip():
        return False, "empty_prompt"
    normalized = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, normalized):
            return True, f"prompt_injection_detected:{pattern}"
    return False, "clean_prompt"


def requires_high_risk_approval(action: str, tool_risk: str) -> bool:
    return action == "tool.invoke" and tool_risk == "high"
