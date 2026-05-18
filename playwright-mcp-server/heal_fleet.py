"""
heal_fleet.py — Parallel Self-Healing Orchestrator
====================================================
Runs ALL failing tests through the Triage → Heal pipeline simultaneously.

Usage:
    python heal_fleet.py                                      # auto-discover all Tests/*.cs
    python heal_fleet.py Tests/LoginTests.cs Tests/CartTests.cs  # specific files
    python heal_fleet.py --max-sessions 3                     # limit concurrency

Each healable test gets its own browser session (session_id = "heal-<TestName>")
and its own Playwright instance. All heals run in parallel via asyncio.gather.

Exit code:
    0 = all healable tests healed successfully
    1 = at least one test could not be healed
"""

import argparse
import asyncio
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# ── MCP tool imports ────────────────────────────────────────────────────────
from tools.browser_tools import BrowserSessionManager, BrowserTools
from tools.element_inspector import ElementInspector
from tools.page_object_generator import LocatorValidator
from tools.test_runner import TestRunner
from tools.failure_triage import FailureTriage


# ── Constants ───────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent / "test_project"
TRIAGE_DIR = Path(__file__).resolve().parent.parent / ".triage"
DEFAULT_MAX_SESSIONS = 10


# ── Data classes ────────────────────────────────────────────────────────────
class FleetResult:
    def __init__(self, test_file: str):
        self.test_file = test_file
        self.page_object_file: Optional[str] = None
        self.triage_category: str = "pending"
        self.triage_confidence: float = 0.0
        self.heal_recommended: bool = False
        self.heal_status: str = "SKIPPED"  # HEALED / SKIPPED / REVERTED / ESCALATED / ERROR
        self.broken_locators: List[Dict] = []
        self.fixes_applied: List[Dict] = []
        self.final_pass: bool = False
        self.artifact_path: Optional[str] = None
        self.error: Optional[str] = None
        self.duration_s: float = 0.0


# ── Helpers ─────────────────────────────────────────────────────────────────
def _infer_page_object(test_file: str) -> Optional[str]:
    """HealableLocatorTests.cs → HealableLocatorPage.cs"""
    name = Path(test_file).stem  # e.g. HealableLocatorTests
    page_name = name.replace("Tests", "Page")
    candidate = Path(test_file).parent.parent / "Pages" / f"{page_name}.cs"
    return str(candidate) if candidate.exists() else None


def _read_url_from_page_object(page_object_file: str) -> Optional[str]:
    """Extract the Url constant from a Page Object .cs file."""
    return TestRunner._read_url_from_page_object(page_object_file)


def _write_artifact(result: FleetResult, test_output: str) -> str:
    """Write a triage artifact to .triage/ and return its path."""
    TRIAGE_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    test_name = Path(result.test_file).stem
    filename = f"{test_name}-{ts}.json"
    path = TRIAGE_DIR / filename

    artifact = {
        "version": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "test_file": result.test_file,
        "page_object_file": result.page_object_file,
        "page_url": _read_url_from_page_object(result.page_object_file) if result.page_object_file else None,
        "verdict": {
            "category": result.triage_category,
            "confidence": result.triage_confidence,
            "heal_recommended": result.heal_recommended,
        },
        "broken_locators": result.broken_locators,
        "raw_test_output_excerpt": test_output[:2000],
        "fleet_mode": True,
    }

    path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    result.artifact_path = str(path)
    return str(path)


# ── Single test pipeline ───────────────────────────────────────────────────
async def _heal_one(
    test_file: str,
    session_id: str,
    sm: BrowserSessionManager,
    semaphore: asyncio.Semaphore,
) -> FleetResult:
    """Run triage → heal for a single test file with its own browser session."""

    result = FleetResult(test_file)
    start = time.perf_counter()

    bt = BrowserTools(sm)
    ei = ElementInspector(sm)
    lv = LocatorValidator(sm)
    runner = TestRunner()
    triage = FailureTriage()

    async with semaphore:  # throttle concurrency
        try:
            # ── Phase 1: Run test & triage ──────────────────────────────────
            test_result = await runner.run_test(test_file)

            if test_result.get("passed"):
                result.triage_category = "already-passing"
                result.heal_status = "SKIPPED"
                result.final_pass = True
                result.duration_s = time.perf_counter() - start
                return result

            # Classify
            classification = triage.classify(
                test_output=test_result.get("output", "") + "\n" + test_result.get("errors", ""),
            )
            result.triage_category = classification["category"]
            result.triage_confidence = classification["confidence"]
            result.heal_recommended = classification["heal_recommended"]
            result.broken_locators = test_result.get("locator_errors", [])

            # Resolve page object
            result.page_object_file = _infer_page_object(test_file)

            # Write artifact
            _write_artifact(result, test_result.get("output", ""))

            # ── Phase 2: Gate check ─────────────────────────────────────────
            if not result.heal_recommended:
                result.heal_status = "SKIPPED"
                result.duration_s = time.perf_counter() - start
                return result

            if not result.page_object_file:
                result.heal_status = "ESCALATED"
                result.error = "Could not find Page Object file"
                result.duration_s = time.perf_counter() - start
                return result

            page_url = _read_url_from_page_object(result.page_object_file)
            if not page_url:
                result.heal_status = "ESCALATED"
                result.error = "No Url constant in Page Object"
                result.duration_s = time.perf_counter() - start
                return result

            # ── Phase 3: Heal (with dedicated browser session) ──────────────
            await bt.launch(headless=True, session_id=session_id)
            await bt.navigate(page_url, session_id=session_id)

            # Validate broken locators on the live page
            broken_selectors = [loc["locator"] for loc in result.broken_locators]
            validation = await lv.validate_locators(broken_selectors, session_id=session_id)

            # For each broken locator, find a fix via suggest_fix
            page_path = Path(result.page_object_file)
            content = page_path.read_text(encoding="utf-8")
            original_content = content  # keep for revert

            fixes_applied = []
            for loc in result.broken_locators:
                broken = loc["locator"]
                suggestion = await lv.suggest_fix(broken, session_id=session_id)

                if not suggestion.get("success") or not suggestion.get("candidates"):
                    # Try element inspector as fallback
                    purpose = re.sub(r'[#.\[\]\'\"=]', ' ', broken)
                    purpose = ' '.join(w for w in purpose.split() if len(w) > 2)[:30] or "element"
                    insp = await ei.inspect(purpose, session_id=session_id)
                    if insp.get("success") and insp.get("elements"):
                        best = insp["elements"][0]
                        new_sel = best.get("locator", {}).get("playwright", "")
                        if new_sel:
                            fixes_applied.append({
                                "broken": broken,
                                "fixed": new_sel,
                                "strategy": "element-inspector",
                                "confidence": 0.60,
                            })
                            escaped = re.escape(broken)
                            cs_safe = new_sel.replace("\\", "\\\\").replace('"', '\\"')
                            content = re.sub(
                                rf'Locator\(\s*"{escaped}"\s*\)',
                                f'Locator("{cs_safe}")',
                                content,
                            )
                    continue

                top = suggestion["candidates"][0]

                # Only auto-apply if safe
                if suggestion.get("auto_apply_safe") or top.get("confidence", 0) >= 0.70:
                    new_sel = top["locator"]
                    fixes_applied.append({
                        "broken": broken,
                        "fixed": new_sel,
                        "strategy": top["strategy"],
                        "confidence": top["confidence"],
                    })
                    escaped = re.escape(broken)
                    cs_safe = new_sel.replace("\\", "\\\\").replace('"', '\\"')
                    content = re.sub(
                        rf'Locator\(\s*"{escaped}"\s*\)',
                        f'Locator("{cs_safe}")',
                        content,
                    )

            # Write the fixed page object
            if fixes_applied:
                page_path.write_text(content, encoding="utf-8")
                result.fixes_applied = fixes_applied

            # ── Phase 4: Re-run and verify ──────────────────────────────────
            retest = await runner.run_test(test_file)

            if retest.get("passed"):
                result.heal_status = "HEALED"
                result.final_pass = True
            else:
                # Revert and mark escalated
                page_path.write_text(original_content, encoding="utf-8")
                result.heal_status = "REVERTED"
                result.final_pass = False

        except Exception as e:
            result.heal_status = "ERROR"
            result.error = str(e)
        finally:
            # Always close browser session
            try:
                await bt.close(session_id=session_id)
            except Exception:
                pass
            result.duration_s = time.perf_counter() - start

    return result


# ── Fleet orchestrator ──────────────────────────────────────────────────────
async def run_fleet(test_files: List[str], max_sessions: int = DEFAULT_MAX_SESSIONS) -> List[FleetResult]:
    """Run the triage → heal pipeline for all test files in parallel."""

    sm = BrowserSessionManager()
    semaphore = asyncio.Semaphore(max_sessions)

    tasks = []
    for i, tf in enumerate(test_files):
        test_name = Path(tf).stem.replace("Tests", "")
        session_id = f"heal-{test_name}-{i}"
        tasks.append(_heal_one(tf, session_id, sm, semaphore))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Convert exceptions to FleetResult
    final: List[FleetResult] = []
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            fr = FleetResult(test_files[i])
            fr.heal_status = "ERROR"
            fr.error = str(r)
            final.append(fr)
        else:
            final.append(r)

    return final


# ── Report ──────────────────────────────────────────────────────────────────
def print_report(results: List[FleetResult], total_time: float):
    """Print a summary table."""

    # Status symbols
    sym = {
        "HEALED": "\033[92m✓ HEALED\033[0m",
        "SKIPPED": "\033[93m⊘ SKIPPED\033[0m",
        "REVERTED": "\033[91m⟲ REVERTED\033[0m",
        "ESCALATED": "\033[91m⚠ ESCALATED\033[0m",
        "ERROR": "\033[91m✗ ERROR\033[0m",
    }

    healed = sum(1 for r in results if r.heal_status == "HEALED")
    skipped = sum(1 for r in results if r.heal_status == "SKIPPED")
    failed = sum(1 for r in results if r.heal_status in ("REVERTED", "ESCALATED", "ERROR"))
    passing = sum(1 for r in results if r.final_pass)

    print()
    print("=" * 78)
    print("  FLEET PARALLEL HEAL REPORT")
    print("=" * 78)
    print(f"  Total tests:  {len(results)}")
    print(f"  Healed:       {healed}")
    print(f"  Skipped:      {skipped}  (already passing or non-locator failure)")
    print(f"  Failed:       {failed}  (reverted / escalated / error)")
    print(f"  Final green:  {passing}/{len(results)}")
    print(f"  Total time:   {total_time:.1f}s  (parallel)")
    print("-" * 78)
    print(f"  {'Test':<35} {'Triage':<20} {'Heal':<15} {'Time':>6}")
    print("-" * 78)

    for r in results:
        test_name = Path(r.test_file).stem
        triage_str = f"{r.triage_category} ({r.triage_confidence:.2f})"
        heal_str = sym.get(r.heal_status, r.heal_status)
        time_str = f"{r.duration_s:.1f}s"
        print(f"  {test_name:<35} {triage_str:<20} {heal_str:<15} {time_str:>6}")

        if r.fixes_applied:
            for fix in r.fixes_applied:
                print(f"    └─ {fix['broken']} → {fix['fixed']}  ({fix['strategy']}, {fix['confidence']:.2f})")
        if r.error:
            print(f"    └─ Error: {r.error}")

    print("=" * 78)

    # Write summary artifact
    TRIAGE_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary_path = TRIAGE_DIR / f"fleet-summary-{ts}.json"
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tests": len(results),
        "healed": healed,
        "skipped": skipped,
        "failed": failed,
        "final_green": passing,
        "total_time_s": round(total_time, 1),
        "results": [
            {
                "test_file": r.test_file,
                "triage_category": r.triage_category,
                "triage_confidence": r.triage_confidence,
                "heal_status": r.heal_status,
                "final_pass": r.final_pass,
                "fixes": r.fixes_applied,
                "artifact": r.artifact_path,
                "error": r.error,
                "duration_s": round(r.duration_s, 1),
            }
            for r in results
        ],
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n  Summary artifact: {summary_path}")


# ── Cleanup ──────────────────────────────────────────────────────────────────
def _cleanup_stale_artifacts(max_age_minutes: int = 60):
    """Delete .triage/ artifacts older than max_age_minutes."""
    if not TRIAGE_DIR.exists():
        print("No .triage/ directory found.")
        return
    cutoff = datetime.now(timezone.utc).timestamp() - max_age_minutes * 60
    removed = 0
    for f in TRIAGE_DIR.iterdir():
        if f.is_file() and f.stat().st_mtime < cutoff:
            f.unlink()
            removed += 1
    print(f"Cleaned up {removed} artifact(s) older than {max_age_minutes} minutes from .triage/")


# ── CLI ─────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Parallel self-healing fleet: triage + heal all failing tests concurrently."
    )
    parser.add_argument(
        "tests", nargs="*",
        help="Test .cs files to heal. If none given, auto-discovers test_project/Tests/*.cs",
    )
    parser.add_argument(
        "--max-sessions", type=int, default=DEFAULT_MAX_SESSIONS,
        help=f"Max concurrent browser sessions (default: {DEFAULT_MAX_SESSIONS})",
    )
    parser.add_argument(
        "--project", type=str, default=str(PROJECT_ROOT),
        help="Path to the test project root",
    )
    parser.add_argument(
        "--cleanup", type=int, nargs="?", const=60, default=None, metavar="MINUTES",
        help="Delete .triage/ artifacts older than N minutes (default: 60) and exit",
    )
    args = parser.parse_args()

    # Handle --cleanup
    if args.cleanup is not None:
        _cleanup_stale_artifacts(args.cleanup)
        sys.exit(0)

    # Discover test files
    if args.tests:
        test_files = [str(Path(t).resolve()) for t in args.tests]
    else:
        test_dir = Path(args.project) / "Tests"
        test_files = sorted(str(f) for f in test_dir.glob("*Tests.cs"))

    if not test_files:
        print("No test files found.")
        sys.exit(1)

    print(f"\nFleet: {len(test_files)} test(s), max {args.max_sessions} parallel sessions\n")
    for tf in test_files:
        print(f"  • {Path(tf).name}")

    start = time.perf_counter()
    results = asyncio.run(run_fleet(test_files, max_sessions=args.max_sessions))
    elapsed = time.perf_counter() - start

    print_report(results, elapsed)

    all_ok = all(r.final_pass for r in results)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
