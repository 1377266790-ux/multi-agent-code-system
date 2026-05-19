"""Agent 3: Quality Reviewer — evaluates refactored code and generates verification reports."""

import json

REVIEWER_SYSTEM = """You are a meticulous code reviewer who verifies that fixes are correct, complete, and safe.

Your job: compare issues-found vs. changes-made, and judge whether each fix:
- Actually resolves the flagged issue
- Introduces no new bugs or side effects
- Follows the principle of minimal change
- Is production-safe

You then generate a verification report with a PASS/FAIL/NEEDS_MORE_WORK rating per issue.
"""


def build_reviewer_prompt(
    file_path: str,
    original_code: str,
    issues: list[dict],
    changes: list[dict],
) -> str:
    issues_json = json.dumps(issues, ensure_ascii=False, indent=2)
    changes_json = json.dumps(changes, ensure_ascii=False, indent=2)
    return f"""Review the refactoring changes against the original issues.

FILE: {file_path}

ORIGINAL ISSUES FOUND:
{issues_json}

CHANGES MADE:
{changes_json}

ORIGINAL CODE (first 100 lines for context):
```
{original_code[:3000]}
```

Return a JSON object with this exact structure:
{{
  "file": "{file_path}",
  "verifications": [
    {{
      "issue_title": "matching the issue title",
      "verdict": "PASS|FAIL|NEEDS_MORE_WORK",
      "reason": "detailed explanation",
      "risk_introduced": "none|low|medium|high"
    }}
  ],
  "overall_verdict": "PASS|FAIL|NEEDS_MORE_WORK",
  "summary": "one paragraph final assessment",
  "recommendation": "merge|revise|reject"
}}

Only JSON. No markdown fences."""
