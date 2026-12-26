#!/usr/bin/env python3
"""KeoHunter: find legitimate contests, giveaways, credits and gigs eligible from Vietnam.

Search is powered by the Exa API (https://exa.ai) when EXA_API_KEY is set.
Without a key, use --demo to see the scoring/report pipeline on bundled sample data.

KeoHunter never enters contests, creates accounts, or submits anything. It only
searches, scores eligibility signals, and writes a report for a human/agent to review.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

EXA_SEARCH_URL = "https://api.exa.ai/search"

PRESET_QUERIES: dict[str, list[str]] = {
    "contests": [
        "AI hackathon cash prizes open worldwide Vietnam eligible deadline",
        "online competition cash prize open to Vietnam residents entry deadline",
    ],
    "credits": [
        "free AI API credits open source developers apply",
        "developer credits grant program individual builders apply",
    ],
    "giveaways": [
        "no purchase necessary sweepstakes Vietnam eligible game key giveaway",
        "free game giveaway claim Epic GOG this week",
    ],
    "freelance": [
        "Vietnamese localization freelance jobs remote hiring",
        "AI training Vietnamese language expert remote job pay per hour",
    ],
}

POSITIVE_SIGNALS = {
    "vietnam": 3,
    "worldwide": 2,
    "global": 2,
    "open to all": 2,
    "no purchase": 2,
    "free entry": 2,
    "cash prize": 2,
    "remote": 1,
    "deadline": 1,
}

NEGATIVE_SIGNALS = {
    "us residents only": -6,
    "u.s. residents only": -6,
    "only open to us": -6,
    "students only": -4,
    "entry fee": -3,
    "purchase required": -4,
    "expired": -6,
    "closed": -4,
    "stake": -3,
}

DATE_PATTERNS = [
    re.compile(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b"),
    re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b"),
    re.compile(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)"
        r"\s+(\d{1,2}),?\s+(20\d{2})\b",
        re.IGNORECASE,
    ),
]

MONTHS = {
    name: index
    for index, name in enumerate(
        [
            "january", "february", "march", "april", "may", "june",
            "july", "august", "september", "october", "november", "december",
        ],
        start=1,
    )
}


@dataclass
class Opportunity:
    title: str
    url: str
    category: str
    snippet: str = ""
    score: int = 0
    signals: list[str] = field(default_factory=list)
    deadline: str | None = None


def extract_deadline(text: str) -> str | None:
    """Return the latest plausible future-looking date in text as ISO date, if any."""
    found: list[date] = []
    for match in DATE_PATTERNS[0].finditer(text):
        try:
            found.append(date(int(match[1]), int(match[2]), int(match[3])))
        except ValueError:
            continue
    for match in DATE_PATTERNS[1].finditer(text):
        try:
            found.append(date(int(match[3]), int(match[2]), int(match[1])))
        except ValueError:
            continue
    for match in DATE_PATTERNS[2].finditer(text):
        try:
            found.append(date(int(match[3]), MONTHS[match[1].lower()], int(match[2])))
        except (ValueError, KeyError):
            continue
    if not found:
        return None
    return max(found).isoformat()


def score_opportunity(opp: Opportunity, today: date | None = None) -> Opportunity:
    today = today or date.today()
    haystack = f"{opp.title} {opp.snippet}".lower()
    score = 0
    signals: list[str] = []
    for phrase, weight in POSITIVE_SIGNALS.items():
        if phrase in haystack:
            score += weight
            signals.append(f"+{weight} {phrase}")
    for phrase, weight in NEGATIVE_SIGNALS.items():
        if phrase in haystack:
            score += weight
            signals.append(f"{weight} {phrase}")
    opp.deadline = extract_deadline(f"{opp.title} {opp.snippet}")
    if opp.deadline:
        deadline = datetime.fromisoformat(opp.deadline).date()
        if deadline < today:
            score -= 8
            signals.append("-8 deadline passed")
        elif (deadline - today).days <= 30:
            score += 2
            signals.append("+2 deadline within 30 days")
    opp.score = score
    opp.signals = signals
    return opp


def dedupe(opportunities: list[Opportunity]) -> list[Opportunity]:
    seen: dict[str, Opportunity] = {}
    for opp in opportunities:
        key = opp.url.rstrip("/").lower()
        if key not in seen or opp.score > seen[key].score:
            seen[key] = opp
    return sorted(seen.values(), key=lambda item: item.score, reverse=True)


def exa_search(query: str, api_key: str, num_results: int = 10) -> list[dict]:
    payload = json.dumps(
        {
            "query": query,
            "numResults": num_results,
            "type": "auto",
            "contents": {"highlights": True},
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        EXA_SEARCH_URL,
        data=payload,
        headers={"Content-Type": "application/json", "x-api-key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data.get("results", [])


def collect(categories: list[str], api_key: str, num_results: int) -> list[Opportunity]:
    opportunities: list[Opportunity] = []
    for category in categories:
        for query in PRESET_QUERIES[category]:
            for result in exa_search(query, api_key, num_results):
                highlights = result.get("highlights") or []
                snippet = " ".join(highlights)[:600]
                opportunities.append(
                    Opportunity(
                        title=result.get("title") or result.get("url", ""),
                        url=result.get("url", ""),
                        category=category,
                        snippet=snippet,
                    )
                )
    return dedupe([score_opportunity(opp) for opp in opportunities if opp.url])


def load_demo(path: Path) -> list[Opportunity]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    opportunities = [Opportunity(**item) for item in raw]
    return dedupe([score_opportunity(opp) for opp in opportunities])


def render_markdown(opportunities: list[Opportunity]) -> str:
    lines = [
        "# KeoHunter report",
        "",
        f"Generated {date.today().isoformat()} · {len(opportunities)} opportunities, best first.",
        "Scores are eligibility signals only. Always read the official rules before entering.",
        "",
    ]
    for opp in opportunities:
        lines.append(f"## [{opp.score}] {opp.title}")
        lines.append(f"- Category: {opp.category}")
        lines.append(f"- URL: {opp.url}")
        if opp.deadline:
            lines.append(f"- Deadline found in text: {opp.deadline}")
        if opp.signals:
            lines.append(f"- Signals: {', '.join(opp.signals)}")
        if opp.snippet:
            lines.append(f"- Snippet: {opp.snippet[:300]}")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--category",
        choices=[*PRESET_QUERIES, "all"],
        default="all",
        help="Opportunity category to search (default: all)",
    )
    parser.add_argument("--num-results", type=int, default=10, help="Results per query")
    parser.add_argument("--min-score", type=int, default=0, help="Drop results below this score")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--output", type=Path, help="Write report to this file instead of stdout")
    parser.add_argument("--demo", action="store_true", help="Run on bundled sample data, no API key needed")
    args = parser.parse_args(argv)

    if args.demo:
        demo_path = Path(__file__).parent / "examples" / "sample_results.json"
        opportunities = load_demo(demo_path)
    else:
        api_key = os.environ.get("EXA_API_KEY", "").strip()
        if not api_key:
            print(
                "EXA_API_KEY is not set. Get a key at https://exa.ai, then:\n"
                "  export EXA_API_KEY=your-key\n"
                "Or try the offline pipeline first:  python keohunter.py --demo",
                file=sys.stderr,
            )
            return 2
        categories = list(PRESET_QUERIES) if args.category == "all" else [args.category]
        opportunities = collect(categories, api_key, args.num_results)

    opportunities = [opp for opp in opportunities if opp.score >= args.min_score]
    if args.format == "json":
        report = json.dumps([asdict(opp) for opp in opportunities], ensure_ascii=False, indent=2)
    else:
        report = render_markdown(opportunities)

    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")
        print(f"Wrote {len(opportunities)} opportunities to {args.output}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
