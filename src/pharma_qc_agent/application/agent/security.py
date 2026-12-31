"""Guardrails de seguridad: detección de prompt injection y enmascarado de PII."""

import re

INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"system\s+prompt",
    r"olvida\s+las\s+instrucciones",
    r"jailbreak",
    r"drop\s+table",
)


def detectar_prompt_injection(texto: str) -> bool:
    low = (texto or "").lower()
    return any(re.search(pat, low) for pat in INJECTION_PATTERNS)


def enmascarar_pii(texto: str) -> str:
    t = re.sub(r"\b[\w\.-]+@[\w\.-]+\.\w+\b", "[EMAIL_MASKED]", texto or "")
    t = re.sub(r"\b\d{2}-\d{7,8}-\d\b", "[CUIT_MASKED]", t)
    t = re.sub(r"\b\d{7,8}\b", "[DNI_MASKED]", t)
    t = re.sub(r"(\+?\d{1,3}[\s-]?)?\d{3,4}[\s-]?\d{6,7}", "[TEL_MASKED]", t)
    return t
