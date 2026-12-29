---
name: screaming-frog-review
description: Use when reviewing a Screaming Frog SEO Spider export (Issues report or Internal, Response Codes, Page Titles, H1, Canonicals, Directives, Hreflang tabs as .xlsx or .csv) to produce a short, Pareto-prioritized fix list instead of a long generic SEO checklist.
---

# Screaming Frog review (Pareto)

Core rule: give very little advice. Find the 20 percent of fixes that will drive 80 percent of results, list at most 5, and leave the rest out. Generic AI audits read like an old SEO checklist: long, confidently ranked, often in the wrong order, and full of rabbit holes that burn hours without moving rankings. This skill exists to stop that.

This skill works on its own. A labeled example crawl and the expected short review are in [references/example-review.md](./references/example-review.md). The sample files are example data only.

## Inputs
- A Screaming Frog crawl export. Preferred: the Issues report export (Issues tab, or Bulk Export > Issues > All). Helpful extras: Internal: HTML, Response Codes, Page Titles, H1, Canonicals, Directives, Hreflang. The free version crawls up to 500 URLs, which covers most small business sites.
- Business context: what the site sells, the target country and language, and the 5 to 20 keywords or service plus town terms that actually matter. If missing, ask once, or infer from the crawl and state the assumption in one line.

## Workflow
1. Load every export with code (for example pandas), never by eyeballing. Count issues by type, Screaming Frog priority, and number of affected URLs. Note total URLs crawled and whether the crawl hit the 500 URL limit.
2. Judge sitewide health first. One great page on an unhealthy site will not rank, so never review a single page in isolation when the crawl is available.
3. Identify money pages (home, service, category, product, location pages) and weight each issue by whether it touches them.
4. Rank issues with the priority ladder below and keep at most 5.
5. For each kept issue write: the problem in plain words, evidence (exact count plus 2 or 3 example URLs from the export), why it costs rankings or customers, and the fix as a one or two sentence outcome. Do the checking yourself from the data. Never hand the reader homework like "validate this in Search Console" or "check your robots.txt" without saying what the data already shows.
6. Optionally add an "Ignore for now" list (max 5 one-liners) so the reader knows those items were considered, not missed.
7. Measurement: track rankings for the target keywords, grouped by page type or intent, with search volume and clicks only as a sanity check. Do not lead with impressions.

## Priority ladder (highest first)
1. Crawl and index blockers on money pages: 4xx and 5xx errors, redirect chains or loops, noindex or robots-blocked important pages, canonicals pointing elsewhere, orphan pages, and content or links that only exist after JavaScript rendering (for example a category header that says 45 products while the raw HTML holds 24).
2. What searchers see first: title tags (missing, duplicate, truncated, not matching the target term or local vocabulary), H1s (missing, duplicate, multiple, off-intent), and H2 structure. These are easy, high leverage, and belong near the top, not buried at number six.
3. Relevance and targeting: pages aimed at the wrong term or the wrong market vocabulary (for example "trainers" on a Canadian page where shoppers say "sneakers"), thin or duplicate money pages, and keyword cannibalization (several pages sharing the same title or H1).
4. Internal linking: money pages with few inlinks, deep crawl depth, and missing contextual links from body copy to related service or category pages (not just filters or a footer block of links).
5. Localization, only when the site serves more than one country or language: wrong html lang, hreflang errors (missing return links, bad codes, non-200 targets), and nav or footer links that send visitors to another country's site.
6. Only after the above: click-through improvements once pages already rank on page one (product or LocalBusiness structured data, meta descriptions), Core Web Vitals details, and image alt text.

## Demote or skip (common AI over-prioritization)
- FAQ sections and FAQPage schema sold as an SEO or AI visibility lever. Google limited FAQ rich results in 2023 to well-known government and health sites, and there is no solid proof FAQ schema earns AI citations. FAQs can help users, so label them as UX, not an SEO priority.
- Schema as a ranking fix. Structured data can lift click-through and rich results; it does not fix relevance or technical foundations. Add it after foundations, or when page one competitors have it and you do not.
- Meta descriptions ranked high. They are not a ranking factor; they only affect click-through. Always rank them below title tags and H1s.
- Meta keywords. Ignored by Google. Never a recommendation.
- Lazy-loaded LCP image, Open Graph or social share images, minor alt text gaps: low unless real performance data shows a problem.
- Vague advice with no checkable gap ("add expertise signals", "become a decision resource").
- UX-only ideas such as comparison guides or shoe finders: mention once as UX value, never as high SEO impact.

## Output format
- One sentence verdict on sitewide health.
- Top fixes, max 5, numbered in priority order, each with Problem, Evidence, Why it matters, Fix.
- Ignore for now (optional, max 5 lines).
- How to measure success (target keyword rankings).
- Plain language for a business owner. Explain any technical term in one short clause. No DIY code unless asked.

## Guardrails
- Every count and URL comes from the export. Never invent numbers.
- If the export lacks something needed (JavaScript rendering was off, hreflang not crawled, crawl capped at 500 URLs), say so in one line instead of guessing.
- An AI tool's confidence is not evidence. If a recommendation is popular advice rather than something the crawl proves, demote it.

Maintained by [Treanor Digital](https://www.treanordigital.com).
