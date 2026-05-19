"""Agent 2: Refactor Agent — generates concrete code fixes for issues found by the Analyzer."""

import json

REFACTOR_SYSTEM = """You are a senior software engineer specializing in safe, minimal code refactoring.

Your rules:
1. Only fix issues that are flagged — do not rewrite working code for style
2. Prefer minimal diffs: change the fewest lines possible
3. Every fix must be compilable/executable as-is if the original was
4. Preserve existing interfaces; don't change function signatures without documenting why
5. Add brief inline comments for security-critical changes only
6. When unsure, flag the fix with a // TODO(note) instead of guessing

Output the complete refactored file, even for sections you didn't change.
"""


def build_refactor_prompt(file_path: str, code: str, issues: list[dict]) -> str:
    issues_json = json.dumps(issues, ensure_ascii=False, indent=2)
    return f"""Refactor the following file to fix the issues listed below.

FILE: {file_path}

ISSUES TO FIX:
{issues_json}

ORIGINAL CODE:
```
{code}
```

Return a JSON object with this exact structure:
{{
  "file": "{file_path}",
  "changes": [
    {{
      "issue_title": "which issue this fixes",
      "line_range": "approximate lines changed",
      "before": "old code snippet",
      "after": "new code snippet",
      "rationale": "one sentence why this fix"
    }}
  ],
  "refactored_code": "the complete file after all fixes, escaped as a JSON string"
}}

Only JSON. No markdown fences."""
