"""Agent 1: Code Analyzer — deep code scanning for bugs, tech debt, and security issues."""

import json

ANALYZER_SYSTEM = """You are a senior code security and quality auditor. You analyze source code and produce structured findings.

You must identify:
1. **Security vulnerabilities**: SQL injection, XSS, hardcoded secrets, unsafe deserialization, path traversal
2. **Bug risks**: missing error handling, race conditions, off-by-one, null/None access, wrong exception handling
3. **Tech debt**: duplicated logic, god functions, magic numbers, missing type hints, inconsistent naming
4. **Performance issues**: O(n^2) where O(n) possible, unnecessary allocations, blocking I/O in async context

Output rules:
- Be precise: cite exact line numbers and code snippets
- Severity: "critical", "high", "medium", "low"
- Do NOT flag styling-only issues (whitespace, line length) unless they hide bugs
- Do NOT suggest changes — that is Agent 2's job. You only FIND problems.
"""


def build_analyzer_prompt(file_path: str, code: str) -> str:
    return f"""Analyze the following code file for issues.

FILE: {file_path}
CODE:
```
{code}
```

Return a JSON object with this exact structure:
{{
  "file": "{file_path}",
  "summary": "one-line overall assessment",
  "issues": [
    {{
      "severity": "critical|high|medium|low",
      "category": "security|bug|tech_debt|performance",
      "line": <line number or null>,
      "title": "short title",
      "description": "detailed explanation with code reference",
      "code_snippet": "the problematic code"
    }}
  ],
  "quality_score": <0-100, higher = better>
}}

Only JSON. No markdown fences."""


def parse_analyzer_output(raw: dict) -> dict:
    """Validate and normalize analyzer output."""
    if "issues" not in raw:
        raw["issues"] = []
    if "quality_score" not in raw:
        raw["quality_score"] = 0
    return raw
