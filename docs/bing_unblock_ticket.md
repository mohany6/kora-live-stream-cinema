# Microsoft Bing Webmaster Tools — Dec 8 Indexation Hold Unblock Ticket

## 1. Pre-Submission Checklist (Do These First)
1. **Paste Updated Blogger Theme:** In Blogger Dashboard → **Theme** → **Edit HTML**, replace with the regenerated `blogger_theme/kora_pro_blogger_theme.xml` and click **Save** (removes duplicate `og:title`, `og:url`, and empty `og:description`).
2. **Set Blog Description:** In Blogger Dashboard → **Settings** → **Basic** → **Description**, paste:
   > مدرج 360 - مباريات اليوم مباشر وجدول مواعيد وماتشات اليوم بتوقيت القاهرة ومكة والمغرب، نتائج المباريات، القنوات الناقلة والمفتوحة، ترتيب الدوريات والهدافين وأخبار الكرة من مصادر موثقة.
3. **Run the Morning Workflow Once:** Confirm both evergreen posts are live and `https://modaraj360.blogspot.com/sitemap.xml` shows 2+ `<url>` entries (verify with `python scripts/verify_search_indexing.py`).
4. **Submit Sitemaps in Bing Webmaster Tools → Sitemaps:**
   - `https://modaraj360.blogspot.com/sitemap.xml`
   - `https://modaraj360.blogspot.com/sitemap-pages.xml`
   - `https://modaraj360.blogspot.com/atom.xml?redirect=false&start-index=1&max-results=500`

---

## 2. Copy-Paste Support Ticket Text

Go to **Bing Webmaster Tools → Help (?) → Contact Support → Indexing Issues** and submit:

- **Subject:** Request for manual review — Discovered but not crawled since 08 Dec 2026 (`modaraj360.blogspot.com`)
- **Site URL:** `https://modaraj360.blogspot.com/`
- **Message:**

> Hello Bing Webmaster Support Team,
>
> Our site `https://modaraj360.blogspot.com/` has been stuck in **"Discovered but not crawled — The inspected URL is known to Bing but has some issues which are preventing indexation"** since **08 Dec 2026**, and clicking *Request indexing* has not triggered a recrawl.
>
> We completed a full technical and policy cleanup to ensure strict compliance with Bing Webmaster Guidelines:
> 1. Removed all legacy third-party ad scripts and any crawler-conditional rendering. The site is now completely ad-free and serves identical HTML to bots and users.
> 2. Fixed duplicate Open Graph tags (`og:title`, `og:url`, `og:description`) and verified clean `index, follow` meta directives plus valid `robots.txt` allowing full crawling.
> 3. Published two substantive, daily-updated evergreen football hubs (`sitemap.xml` is now populated and active):
>    - Daily Matches, Live League Standings & Top Scorers Hub
>    - Daily Verified Football News Hub (sourced exclusively from BBC Sport, ESPN, Sky Sports, and FIFA)
> 4. Configured automated daily URL submission via Bing Webmaster `SubmitUrlbatch` API alongside `sitemap.xml`, `sitemap-pages.xml`, and `atom.xml`.
>
> Could you please review `https://modaraj360.blogspot.com/` and lift the crawl/indexation hold if no remaining issues are found?
>
> Thank you!
