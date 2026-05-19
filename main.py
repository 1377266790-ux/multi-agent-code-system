#!/usr/bin/env python3
"""
Multi-Agent Code Intelligence System (MACIS)

Three specialized AI agents collaborate in a closed-loop pipeline:
  1. Code Analyzer   → scans for bugs, security holes, tech debt
  2. Refactor Agent   → generates safe, minimal fixes
  3. Quality Reviewer → verifies fixes and produces a merge recommendation

Usage:
  python main.py                          # Analyze demo_project/
  python main.py --dir /path/to/project   # Analyze custom directory
  python main.py --file path/to/code.py   # Analyze single file
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich import print as rprint

from agents.analyzer import (
    ANALYZER_SYSTEM,
    build_analyzer_prompt,
    parse_analyzer_output,
)
from agents.refactor import REFACTOR_SYSTEM, build_refactor_prompt
from agents.reviewer import REVIEWER_SYSTEM, build_reviewer_prompt
from utils.client import LLMClient, estimate_tokens

console = Console()

STAGE_COLORS = {"analyzer": "cyan", "refactor": "yellow", "reviewer": "green"}


def read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def collect_files(target_dir: str, extensions: tuple = (".py", ".js", ".ts", ".go", ".java")) -> list:
    """Collect source files from a directory."""
    files = []
    for root, _, filenames in os.walk(target_dir):
        # Skip hidden dirs and common non-source dirs
        if any(p.startswith(".") for p in Path(root).parts):
            continue
        if any(skip in root for skip in ["node_modules", "__pycache__", "venv", ".git", "output"]):
            continue
        for fname in filenames:
            if fname.endswith(extensions):
                files.append(os.path.join(root, fname))
    return files


def run_agent_stage(stage_name: str, client: LLMClient, system: str, prompt: str) -> dict:
    """Run one agent stage and print progress."""
    console.print()
    console.print(Rule(f"[bold {STAGE_COLORS[stage_name]}]{stage_name.upper()} AGENT[/bold {STAGE_COLORS[stage_name]}]"))
    console.print(f"  [dim]System prompt: {len(system)} chars | User prompt: {len(prompt)} chars[/dim]")

    t0 = time.time()
    try:
        result = client.chat_json(system=system, prompt=prompt)
        elapsed = time.time() - t0
        console.print(f"  [green]Done in {elapsed:.1f}s[/green]")
        return result
    except Exception as e:
        console.print(f"  [red]Failed: {e}[/red]")
        return {"error": str(e)}


def analyze_file(client: LLMClient, file_path: str) -> Optional[dict]:
    """Full pipeline for one file: analyze → refactor → review."""
    code = read_file(file_path)
    console.print(Panel(f"[bold]{file_path}[/bold]", title="Processing File", border_style="blue"))

    # ---- Stage 1: Analyze ----
    prompt = build_analyzer_prompt(file_path, code)
    analysis = run_agent_stage("analyzer", client, ANALYZER_SYSTEM, prompt)
    if "error" in analysis or not analysis.get("issues"):
        console.print("  [yellow]No issues found or analysis failed. Skipping.[/yellow]")
        return None

    issues = parse_analyzer_output(analysis)
    console.print(f"  [red]Found {len(issues['issues'])} issue(s)[/red]  |  Quality Score: {issues.get('quality_score', '?')}/100")

    # Print issue summary table
    table = Table(title="Issues Detected", show_header=True, header_style="bold red")
    table.add_column("#", style="dim", width=3)
    table.add_column("Severity", width=10)
    table.add_column("Category", width=12)
    table.add_column("Title", width=50)
    for i, issue in enumerate(issues["issues"], 1):
        sev_color = {"critical": "red", "high": "orange1", "medium": "yellow", "low": "dim"}.get(
            issue.get("severity", "low"), "dim"
        )
        table.add_row(
            str(i),
            f"[{sev_color}]{issue.get('severity', '?')}[/{sev_color}]",
            issue.get("category", "?"),
            issue.get("title", "?")[:48],
        )
    console.print(table)

    # ---- Stage 2: Refactor ----
    prompt = build_refactor_prompt(file_path, code, issues["issues"])
    refactor = run_agent_stage("refactor", client, REFACTOR_SYSTEM, prompt)
    if "error" in refactor:
        console.print("  [red]Refactor failed.[/red]")
        return {"file": file_path, "issues": issues["issues"], "refactor": refactor, "review": None}

    changes = refactor.get("changes", [])
    console.print(f"  [yellow]{len(changes)} change(s) generated[/yellow]")
    for ch in changes:
        console.print(f"    - {ch.get('issue_title', '?')[:60]}: {ch.get('rationale', '?')[:80]}")

    # ---- Stage 3: Review ----
    prompt = build_reviewer_prompt(file_path, code, issues["issues"], changes)
    review = run_agent_stage("reviewer", client, REVIEWER_SYSTEM, prompt)

    verdict = review.get("overall_verdict", "?")
    v_color = {"PASS": "green", "FAIL": "red", "NEEDS_MORE_WORK": "yellow"}.get(verdict, "dim")
    console.print(f"  [{v_color}]Verdict: {verdict}[/{v_color}]  |  Recommendation: {review.get('recommendation', '?')}")

    return {
        "file": file_path,
        "analysis": issues,
        "refactor": refactor,
        "review": review,
    }


def generate_html_report(results: list, output_dir: str):
    """Generate a standalone HTML report."""
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_issues = sum(len(r.get("analysis", {}).get("issues", [])) for r in results if r)
    total_fixes = sum(len(r.get("refactor", {}).get("changes", [])) for r in results if r)

    rows_html = ""
    for r in results:
        if not r:
            continue
        fname = r["file"]
        issues = r.get("analysis", {}).get("issues", [])
        review = r.get("review", {})
        verdict = review.get("overall_verdict", "N/A")
        v_color = {"PASS": "#2e7d32", "FAIL": "#c62828", "NEEDS_MORE_WORK": "#f57f17"}.get(verdict, "#666")

        issues_html = ""
        for iss in issues:
            sev_color = {"critical": "#c62828", "high": "#e65100", "medium": "#f9a825", "low": "#9e9e9e"}.get(
                iss.get("severity", "low"), "#9e9e9e"
            )
            issues_html += f"""
            <div style="border-left:3px solid {sev_color}; margin:8px 0; padding:4px 12px;">
              <b>[{iss.get('severity','?').upper()}]</b> {iss.get('title','?')}
              <br><small>{iss.get('description','')[:200]}</small>
            </div>"""

        rows_html += f"""
        <tr>
          <td style="vertical-align:top; padding:12px;">
            <code>{fname}</code><br>
            <span style="color:{v_color}; font-weight:bold;">{verdict}</span>
          </td>
          <td style="padding:12px;">{issues_html}</td>
          <td style="padding:12px;">{review.get('summary', '')[:300]}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<title>MACIS 代码审查报告</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; max-width: 1100px; margin: 40px auto; padding: 20px; background: #fafafa; }}
  h1 {{ color: #1a237e; }}
  .stats {{ display:flex; gap:30px; margin:20px 0; }}
  .stat {{ background:white; border-radius:8px; padding:16px 24px; box-shadow:0 1px 4px rgba(0,0,0,.08); }}
  .stat .num {{ font-size:28px; font-weight:bold; color:#1a237e; }}
  table {{ width:100%; border-collapse:collapse; background:white; border-radius:8px; overflow:hidden; box-shadow:0 1px 4px rgba(0,0,0,.08); }}
  th {{ background:#1a237e; color:white; padding:12px; text-align:left; }}
  td {{ border-bottom:1px solid #eee; }}
  tr:hover {{ background:#f5f5f5; }}
</style>
</head>
<body>
<h1>Multi-Agent Code Intelligence System - 审查报告</h1>
<p>生成时间: {timestamp} | 分析文件数: {len(results)} | 发现问题: {total_issues} | 生成修复: {total_fixes}</p>

<div class="stats">
  <div class="stat"><div class="num">{len(results)}</div>扫描文件</div>
  <div class="stat"><div class="num">{total_issues}</div>发现问题</div>
  <div class="stat"><div class="num">{total_fixes}</div>生成修复</div>
</div>

<table>
<tr><th width="20%">文件</th><th width="45%">问题</th><th width="35%">评审意见</th></tr>
{rows_html}
</table>

<p style="margin-top:30px; color:#999; font-size:13px;">
  Generated by MACIS v1.0 — Multi-Agent Code Intelligence System<br>
  核心架构: 代码分析 Agent → 重构 Agent → 质量审查 Agent (三 Agent 闭环协作)
</p>
</body>
</html>"""

    report_path = os.path.join(output_dir, "report.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)
    console.print(f"\n[bold green]HTML report saved to {report_path}[/bold green]")


def main():
    parser = argparse.ArgumentParser(description="Multi-Agent Code Intelligence System")
    parser.add_argument("--dir", help="Directory to analyze", default=None)
    parser.add_argument("--file", help="Single file to analyze", default=None)
    parser.add_argument("--output", help="Output directory for reports", default="./output")
    parser.add_argument("--provider", default="deepseek", help="LLM provider (deepseek, openai, anthropic)")
    parser.add_argument("--model", default=None, help="Model name override")
    parser.add_argument("--api-key", default=None, help="API key")
    args = parser.parse_args()

    # ---- Banner ----
    console.print()
    console.print(Rule("Multi-Agent Code Intelligence System", style="bold blue"))
    console.print("[dim]Analyzer → Refactor → Reviewer  |  Closed-loop multi-agent pipeline[/dim]")

    # ---- Init client ----
    try:
        client = LLMClient(provider=args.provider, model=args.model, api_key=args.api_key)
        console.print(f"[dim]Provider: {args.provider} | Model: {client.model}[/dim]")
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        console.print("[yellow]Set DEEPSEEK_API_KEY environment variable or pass --api-key[/yellow]")
        sys.exit(1)

    # ---- Collect files ----
    if args.file:
        files = [args.file]
    elif args.dir:
        files = collect_files(args.dir)
    else:
        demo_dir = os.path.join(os.path.dirname(__file__), "demo_project")
        files = collect_files(demo_dir)

    if not files:
        console.print("[red]No source files found to analyze.[/red]")
        sys.exit(1)

    console.print(f"\n[bold]Files to analyze: {len(files)}[/bold]")
    for f in files:
        console.print(f"  [dim]- {f}[/dim]")

    # ---- Run pipeline ----
    total_tokens = 0
    results = []

    for i, file_path in enumerate(files, 1):
        console.print(f"\n[bold blue]═══ File {i}/{len(files)} ═══[/bold blue]")

        try:
            result = analyze_file(client, file_path)
            results.append(result)

            # Rough token estimation
            code_text = read_file(file_path)
            total_tokens += estimate_tokens(code_text) * 3  # analyze + refactor + review
        except Exception as e:
            console.print(f"[red]Pipeline error for {file_path}: {e}[/red]")
            results.append({"file": file_path, "error": str(e)})

    # ---- Final Summary ----
    console.print()
    console.print(Rule("FINAL SUMMARY", style="bold green"))

    successful = sum(1 for r in results if r and r.get("review"))
    total_issues_found = sum(len(r.get("analysis", {}).get("issues", [])) for r in results if r)
    total_changes = sum(len(r.get("refactor", {}).get("changes", [])) for r in results if r)
    passed = sum(1 for r in results if r and r.get("review", {}).get("overall_verdict") == "PASS")

    table = Table(title="Pipeline Statistics")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")
    table.add_row("Files analyzed", str(len(files)))
    table.add_row("Successful pipelines", str(successful))
    table.add_row("Total issues found", str(total_issues_found))
    table.add_row("Total fixes generated", str(total_changes))
    table.add_row("Files passed review", f"{passed}/{successful}")
    table.add_row("Est. tokens consumed", f"~{total_tokens:,}")
    console.print(table)

    # ---- Generate report ----
    valid_results = [r for r in results if r and r.get("analysis")]
    if valid_results:
        generate_html_report(valid_results, args.output)

    # Save raw JSON
    json_path = os.path.join(args.output, "results.json")
    os.makedirs(args.output, exist_ok=True)

    # Build serializable summary
    serializable = []
    for r in results:
        if r:
            serializable.append({
                "file": r.get("file"),
                "error": r.get("error"),
                "analysis": r.get("analysis"),
                "refactor": r.get("refactor"),
                "review": r.get("review"),
            })

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(serializable, f, ensure_ascii=False, indent=2)
    console.print(f"[dim]Raw results saved to {json_path}[/dim]")

    console.print(f"\n[bold green]Done! Analysis complete for {successful}/{len(files)} files.[/bold green]")


if __name__ == "__main__":
    main()
