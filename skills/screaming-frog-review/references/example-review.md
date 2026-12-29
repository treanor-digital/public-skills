# Screaming Frog review: example data

Companion to [SKILL.md](../SKILL.md). This file is example data only. The site, URLs, and counts are fictional. They are not a live crawl.

## Sample input

The 10 row Issues export is in [example-issues-export.csv](./example-issues-export.csv). Treat it as a URL level Issues export from a fictional local plumbing site.

Assumed business context, inferred from the sample titles: the site sells plumbing services in Springfield. Target terms inferred from those titles: emergency drain cleaning, water heater repair, sewer backup, and drain cleaning.

This sample has 10 URLs. It does not include Internal inlinks, Canonicals, Hreflang, or JavaScript rendered HTML, so those checks are out of scope for this example.

## Expected short output

The site is not healthy enough to compete: 3 of 10 sample URLs cannot be indexed, and two of those are service pages.

### Top fixes

1. Two service pages return a 404 error.
   - Problem: Search engines and customers hit a dead end on pages that should sell work.
   - Evidence: 2 URLs. `https://example-plumbing.test/emergency-drain` and `https://example-plumbing.test/water-heater-repair`. Both have Status Code 404 and Issue Name "Response Codes: Internal Client Error (4xx)".
   - Why it matters: A missing page cannot rank, and a customer who clicks it cannot book the job.
   - Fix: Restore both pages at those URLs, or point each old URL to the live replacement with one redirect.

2. The sewer backup page is marked noindex.
   - Problem: The page loads, but the crawl says search engines should leave it out of results. Noindex is a tag that tells search engines not to list the page.
   - Evidence: 1 URL. `https://example-plumbing.test/sewer-backup`. Indexability is Non-Indexable, Status Code 200, Issue Name "Directives: Noindex".
   - Why it matters: This is a money page. If it stays noindex, it will not appear for sewer backup searches.
   - Fix: Remove the noindex directive from that page so it can be indexed.

3. The home page and the services page share the same title tag.
   - Problem: Both pages use the title "Example Plumbing", so search results cannot tell them apart.
   - Evidence: 2 URLs. `https://example-plumbing.test/` and `https://example-plumbing.test/services`. Issue Name "Page Titles: Duplicate".
   - Why it matters: The title is the headline searchers see first. Duplicate titles make it harder for the right page to rank for the right search.
   - Fix: Give each page a unique title that names the service or the business plus the main offer.

4. The drain cleaning page has no H1.
   - Problem: The main on-page heading is missing. An H1 is the primary heading on the page.
   - Evidence: 1 URL. `https://example-plumbing.test/drain-cleaning`. Title 1 is "Drain Cleaning in Springfield | Example Plumbing" and H1-1 is empty. Issue Name "H1: Missing".
   - Why it matters: Searchers and search engines use that heading to confirm the page topic.
   - Fix: Add one H1 that matches the drain cleaning offer and the Springfield wording already in the title.

### Ignore for now

- Missing meta description on `https://example-plumbing.test/blog/frozen-pipes` (1 URL). Meta descriptions affect click-through, not rankings, and this is a blog post.
- Missing image alt text on 2 URLs: `https://example-plumbing.test/about` and `https://example-plumbing.test/blog/water-saving-tips`.
- Contact title over 60 characters on `https://example-plumbing.test/contact` (1 URL). Shorten it later if search results cut it off.
- FAQ schema, extra structured data, and comparison guides are not in this export and are not SEO priorities here.

### How to measure success

Track rankings for emergency drain cleaning, water heater repair, sewer backup, and drain cleaning in Springfield, grouped by service page. Use clicks only as a sanity check after those pages can be indexed and the titles and H1 are unique.
