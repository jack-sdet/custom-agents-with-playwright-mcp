"""
Failure Triage - Classifies failed `dotnet test` runs into actionable categories.

Categories:
  - locator-drift     : selector no longer matches (heal candidate)
  - application-bug   : assertion / business-logic failure (do NOT heal)
  - environment       : network, infra, browser install issues
  - test-data         : missing/empty data, null refs in setup
  - unknown           : insufficient signal

Used by the Self-Healing Locator Agent: only `locator-drift` failures are forwarded
to `suggest_locator_fix` + `fix_locators`. All other categories are escalated.
"""

import re
from typing import Any, Dict, List, Optional, Tuple


# Ordered: first match wins. Each entry: (category, regex, weight)
_RULES: List[Tuple[str, "re.Pattern[str]", float]] = [
    # ---------- locator-drift (safe to heal) ----------
    # NOTE: re.DOTALL so `.` spans newlines — `dotnet test` prints the exception
    # type on one line and the "waiting for Locator(...)" call log on the next.
    ("locator-drift", re.compile(r"(?:System\.)?TimeoutException.*?waiting for (?:locator|selector|Locator)", re.I | re.DOTALL), 0.95),
    ("locator-drift", re.compile(r"Microsoft\.Playwright\.PlaywrightException.*?Timeout.*?exceeded", re.I | re.DOTALL), 0.85),
    ("locator-drift", re.compile(r"strict mode violation", re.I), 0.95),
    ("locator-drift", re.compile(r"resolved to \d+ elements", re.I), 0.90),
    ("locator-drift", re.compile(r"Element is not (?:attached to the DOM|visible)", re.I), 0.80),
    ("locator-drift", re.compile(r"locator\([^)]+\)\.\w+Async.*?Timeout", re.I | re.DOTALL), 0.80),
    ("locator-drift", re.compile(r"failed to find element", re.I), 0.85),
    # Fallback: any Timeout exception that mentions a Locator(...) call anywhere
    ("locator-drift", re.compile(r"TimeoutException[\s\S]*?Locator\(", re.I), 0.85),

    # ---------- environment ----------
    ("environment", re.compile(r"net::ERR_[A-Z_]+", re.I), 0.95),
    ("environment", re.compile(r"Connection refused", re.I), 0.95),
    ("environment", re.compile(r"\b(?:502|503|504)\b\s*(?:Bad Gateway|Service Unavailable|Gateway Timeout)?", re.I), 0.85),
    ("environment", re.compile(r"DNS resolution failed", re.I), 0.95),
    ("environment", re.compile(r"Executable doesn't exist", re.I), 0.95),
    ("environment", re.compile(r"playwright(?:\.ps1)? install", re.I), 0.90),
    ("environment", re.compile(r"socket hang up|ECONNRESET", re.I), 0.85),

    # ---------- test-data ----------
    ("test-data", re.compile(r"NullReferenceException.*(?:Setup|OneTimeSetUp|TestData|Fixture)", re.I), 0.85),
    ("test-data", re.compile(r"InvalidOperationException.*Sequence contains no elements", re.I), 0.85),
    ("test-data", re.compile(r"(?:no rows|empty result|no records|no data) (?:returned|found)", re.I), 0.80),
    ("test-data", re.compile(r"KeyNotFoundException", re.I), 0.70),

    # ---------- application-bug (NEVER heal) ----------
    ("application-bug", re.compile(r"NUnit\.Framework\.AssertionException", re.I), 0.95),
    ("application-bug", re.compile(r"Assert\.(?:That|AreEqual|IsTrue|IsFalse|Multiple)", re.I), 0.90),
    ("application-bug", re.compile(r"Expected:.*\n\s*But was:", re.I), 0.95),
    ("application-bug", re.compile(r"Expect\(.*\)\.To\w+Async.*failed", re.I), 0.85),
]

# DOM-based hints (evaluated against `page_html` if provided)
_HTML_HINTS = [
    ("test-data", re.compile(r'class="[^"]*\b(?:no-data|empty-state|no-results)\b', re.I), 0.75),
    ("environment", re.compile(r"<title[^>]*>\s*(?:502|503|Bad Gateway|Service Unavailable)", re.I), 0.85),
]


class FailureTriage:
    """Classifies `dotnet test` output to gate the self-healing pipeline."""

    def classify(
        self,
        test_output: str,
        screenshot_path: Optional[str] = None,
        page_html: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not test_output:
            return {
                "status": "No test output supplied",
                "category": "unknown",
                "confidence": 0.0,
                "heal_recommended": False,
                "matched_signals": [],
                "success": True,
            }

        matched: List[Dict[str, Any]] = []

        for category, pattern, weight in _RULES:
            m = pattern.search(test_output)
            if m:
                matched.append({
                    "category": category,
                    "weight": weight,
                    "evidence": m.group(0)[:200],
                    "source": "test_output",
                })

        if page_html:
            for category, pattern, weight in _HTML_HINTS:
                m = pattern.search(page_html)
                if m:
                    matched.append({
                        "category": category,
                        "weight": weight,
                        "evidence": m.group(0)[:200],
                        "source": "page_html",
                    })

        # Aggregate scores per category. Application-bug evidence is *blocking*:
        # if we see any assertion failure, we must NOT heal even if a timeout is
        # also present (the timeout may be a downstream symptom).
        scores: Dict[str, float] = {}
        for entry in matched:
            scores[entry["category"]] = max(
                scores.get(entry["category"], 0.0), entry["weight"]
            )

        if not scores:
            return {
                "status": "No known failure signals matched",
                "category": "unknown",
                "confidence": 0.0,
                "heal_recommended": False,
                "matched_signals": [],
                "screenshot_path": screenshot_path,
                "success": True,
            }

        # Hard-gate: assertion failures override everything else.
        if "application-bug" in scores:
            category = "application-bug"
            confidence = scores["application-bug"]
        else:
            category, confidence = max(scores.items(), key=lambda kv: kv[1])

        heal_recommended = (
            category == "locator-drift"
            and confidence >= 0.80
            and "application-bug" not in scores
        )

        return {
            "status": "Classification complete",
            "category": category,
            "confidence": round(confidence, 3),
            "heal_recommended": heal_recommended,
            "category_scores": {k: round(v, 3) for k, v in scores.items()},
            "matched_signals": matched,
            "screenshot_path": screenshot_path,
            "policy": {
                "heal_only": "locator-drift",
                "min_confidence": 0.80,
                "blocking_categories": ["application-bug"],
            },
            "success": True,
        }
