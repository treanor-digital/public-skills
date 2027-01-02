# Treanor Digital skills

This repository holds lightweight, practical `SKILL.md` files for AI coding and writing assistants such as Cursor, Claude Code, Codex, and other compatible tools. Each skill tells an agent how to handle one kind of task, and some include a reference file with templates and decision tables.

## Available skills

- [`grounded-research`](skills/grounded-research/SKILL.md) investigates a question, fact-checks a draft, and sources claims for reports, decks, and articles, then hands over a cited Evidence Brief of what is true and provable. For data-heavy client audits and monthly analytics reports it also builds a `-sources.xlsx` workbook, and an optional script reopens each web source to check that saved excerpts are still present.
- [`answer-first`](skills/answer-first/SKILL.md) structures reports, briefs, decks, proposals, emails, and spreadsheets so busy readers get the recommendation, logic, and ask up front, stated no more strongly than the evidence allows.
- [`human-prose`](skills/human-prose/SKILL.md) edits or audits AI-drafted writing to remove AI tells and match the writer's voice from a sample, while keeping quotes, facts, and certainty unchanged.
- [`clean-visuals`](skills/clean-visuals/SKILL.md) designs and audits slide decks, HTML, PDF, Word, and Google Docs reports, tables, and charts with clear hierarchy, restrained color, and honest chart rules, including forecast charts and a short catalog of audit exhibits. Delivery requires rendering and inspecting every page, a file validity check, and a mechanical check script (Python 3, no dependencies). It also supports an optional `brand-guidelines.md` file (starter template at [`skills/clean-visuals/references/brand-guidelines-template.md`](skills/clean-visuals/references/brand-guidelines-template.md)) and optional base templates (`.pptx`, `.docx`, `.html`, or `.pdf` references) to lock in brand colors, fonts, logos, and layouts. Spreadsheet workbook mechanics stay with dedicated spreadsheet tooling.
- [`pareto-seo-review`](skills/pareto-seo-review/SKILL.md) reviews a Screaming Frog SEO Spider export and returns a short, Pareto-prioritized fix list of at most 5 items, with counts and example URLs taken from the crawl. A labeled sample export and expected review are in [`skills/pareto-seo-review/references/example-review.md`](skills/pareto-seo-review/references/example-review.md).

## Using them together

The four skills form one pipeline for client-ready deliverables: `grounded-research`, then `answer-first`, then `human-prose`, then `clean-visuals`. First, establish what is true and provable with `grounded-research`, and keep a cited Evidence Brief. The Evidence Brief is an internal handoff artifact, not the client deliverable, unless the user asks for it. Next, structure the argument with `answer-first`, so the recommendation, supporting logic, and ask land in the right order, and carry the brief's footnotes and unverified-state labels forward. Then polish the wording and rhythm with `human-prose`, which keeps the footnotes and source labels and restates the research tags in plain language for the reader. Finally, design the slides, report layout, and charts with `clean-visuals`, converting footnotes to the output format, renumbering them once, keeping the shared `Source:` line, and checking that layout edits did not drop any content. When chaining the four skills, bundle any missing intake questions (sources, audience, format, brand/template) into one short opening message rather than stopping four separate times. QA notes go in the chat reply, never inside the client-facing deliverable file.

For high-stakes work, the skills also ask for a fresh-eyes review by a separate agent or person, and say so when only a self-review was possible.

Each skill also works on its own. If a linked skill is not installed, the agent continues and says which pass it skipped. `pareto-seo-review` is a separate crawl-review skill and is not part of that four-skill pipeline.

## Install

### Quick install (recommended)

```bash
npx skills add treanor-digital/public-skills
```

This command is interactive. It detects your agent and lets you pick skills.

Install every skill globally:

```bash
npx skills add treanor-digital/public-skills --skill '*' -g
```

Install one skill:

```bash
npx skills add treanor-digital/public-skills --skill clean-visuals
```

Update installed skills:

```bash
npx skills update
```

### Claude Code plugin install

Add this repository as a marketplace, then install the plugin pack:

```text
/plugin marketplace add treanor-digital/public-skills
/plugin install treanor-digital-skills@treanor-digital
```

### Cursor UI import

In Cursor, open **Settings > Rules > Add Rule > Remote Rule (GitHub)** and enter `https://github.com/treanor-digital/public-skills`.

### Manual install (fallback)

<details>
<summary>Copy skill files by hand</summary>

Clone the repository, then copy a skill folder into your agent's skills directory:

```bash
git clone https://github.com/treanor-digital/public-skills.git treanor-digital-skills
mkdir -p .claude/skills
cp -R treanor-digital-skills/skills/human-prose .claude/skills/human-prose
```

Or download a single `SKILL.md` file:

```bash
mkdir -p .claude/skills/human-prose
curl -fsSL -o .claude/skills/human-prose/SKILL.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/human-prose/SKILL.md
```

For a skill with a reference or script folder, copy the whole folder:

```bash
mkdir -p .claude/skills/grounded-research/references .claude/skills/grounded-research/scripts
curl -fsSL -o .claude/skills/grounded-research/SKILL.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/grounded-research/SKILL.md
curl -fsSL -o .claude/skills/grounded-research/references/source-tiers-and-templates.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/grounded-research/references/source-tiers-and-templates.md
curl -fsSL -o .claude/skills/grounded-research/scripts/check_sources.py https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/grounded-research/scripts/check_sources.py
```

```bash
mkdir -p .claude/skills/answer-first/references
curl -fsSL -o .claude/skills/answer-first/SKILL.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/answer-first/SKILL.md
curl -fsSL -o .claude/skills/answer-first/references/formats-and-examples.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/answer-first/references/formats-and-examples.md
```

```bash
mkdir -p .claude/skills/clean-visuals/references .claude/skills/clean-visuals/scripts
curl -fsSL -o .claude/skills/clean-visuals/SKILL.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/clean-visuals/SKILL.md
curl -fsSL -o .claude/skills/clean-visuals/references/charts-and-layouts.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/clean-visuals/references/charts-and-layouts.md
curl -fsSL -o .claude/skills/clean-visuals/references/brand-guidelines-template.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/clean-visuals/references/brand-guidelines-template.md
curl -fsSL -o .claude/skills/clean-visuals/references/qa-and-file-handoff.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/clean-visuals/references/qa-and-file-handoff.md
curl -fsSL -o .claude/skills/clean-visuals/scripts/check_deliverable.py https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/clean-visuals/scripts/check_deliverable.py
```

```bash
mkdir -p .claude/skills/pareto-seo-review/references
curl -fsSL -o .claude/skills/pareto-seo-review/SKILL.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/pareto-seo-review/SKILL.md
curl -fsSL -o .claude/skills/pareto-seo-review/references/example-review.md https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/pareto-seo-review/references/example-review.md
curl -fsSL -o .claude/skills/pareto-seo-review/references/example-issues-export.csv https://raw.githubusercontent.com/treanor-digital/public-skills/main/skills/pareto-seo-review/references/example-issues-export.csv
```

Claude Code reads skills from `.claude/skills/`, Cursor reads them from `.cursor/skills/`, and Codex reads them from `.agents/skills/` (some older versions use `.codex/skills/`). To use a skill in a tool that has no skills folder, paste the contents of its `SKILL.md` into your project rules.

</details>

## Development

Run the script tests from the repository root:

```bash
python3 -m unittest discover tests
```

## Credits

Some ideas were adapted, in our own words, from other open-source skills: [blader/humanizer](https://github.com/blader/humanizer) (protecting meaning and matching a writing sample), [wshuyi/deep-research](https://github.com/wshuyi/deep-research) (certainty that never rises, and independent review), [appautomaton/presentation](https://github.com/appautomaton/presentation) (the finding that would flip the answer), [zairuilab/consulting-deck](https://github.com/zairuilab/consulting-deck) and [Anthropic's skills](https://github.com/anthropics/skills) (native charts and fresh-eyes checks), and [brianlee0113/hire-your-mck](https://github.com/brianlee0113/hire-your-mck) v1.5.0 (MIT, copyright 2026 Brian Lee: ghost outlines as data requests, rechecking saved excerpts, a sources workbook, forecast charts, and a short exhibit catalog).

Maintained by [Treanor Digital](https://www.treanordigital.com). MIT licensed.
