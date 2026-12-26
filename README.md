# KeoHunter

Find legitimate contests, giveaways, developer credits and freelance gigs that a
person in Vietnam can actually enter — and filter out the ones that only look good
in a headline.

KeoHunter searches the web with [Exa](https://exa.ai), scores each result for
eligibility signals (Vietnam/global eligibility, no-purchase entry, cash prizes,
deadlines, US-only restrictions, entry fees), removes duplicates, and writes a
ranked Markdown or JSON report.

KeoHunter never enters contests, creates accounts, or submits anything. It finds
and ranks opportunities; a human or agent reviews the official rules and decides.

## Why

Opportunity hunting from Vietnam is mostly eligibility triage. A $50,000 prize is
worthless if the rules exclude your country, and a modest credit program with no
star threshold can be worth more than a famous hackathon with 8,000 entrants.
KeoHunter automates the first pass: search broadly, score honestly, read rules
only for the shortlist.

## Quick start

No dependencies. Python 3.10+.

Try the offline pipeline first (bundled sample data, no API key):

```bash
python keohunter.py --demo
```

Run a real search with Exa:

```bash
export EXA_API_KEY=your-key   # get one at https://exa.ai
python keohunter.py --category contests --min-score 3 --output report.md
python keohunter.py --category all --format json --output report.json
```

Categories: `contests`, `credits`, `giveaways`, `freelance`, `all`.

## How scoring works

Each result starts at 0. Positive signals add points (mentions of Vietnam,
worldwide/global eligibility, no purchase necessary, free entry, cash prize,
remote work, a deadline within 30 days). Negative signals subtract points
(US-residents-only, students-only, entry fees, purchase required, staking,
expired/closed, deadlines already passed). Duplicate URLs keep the best score.

Scores are a triage signal, not a verdict. Eligibility always lives in the
official rules, and KeoHunter reports show exactly which signals fired so you
can audit the ranking.

## Roadmap

- Scheduled runs with a diff report (only new opportunities since last run)
- Official-rules verification pass for the top results
- Deadline reminders in Asia/Ho_Chi_Minh time
- More preset queries: AI-training roles, creator challenges, certification vouchers
- Optional Exa Contents enrichment for deadline and prize extraction

Exa is the default (and currently only) search provider: its highlights give
KeoHunter exactly the eligibility and deadline snippets the scorer needs.

## Tests

```bash
python -m unittest discover -s tests
```

## Contributing

Issues and pull requests are welcome, especially new preset queries and
eligibility signals for other countries. Please keep the project honest:
no fake accounts, no automated entries, no geo-circumvention helpers.

## License

MIT. See [LICENSE](LICENSE).
