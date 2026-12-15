# Modaraj 360 — Safe Backlinks & Off-Page Traffic Playbook (2026)

**Target Property:** `https://modaraj360.blogspot.com/`
**Official Facebook Page:** `https://www.facebook.com/profile.php?id=61597175710150`
**Primary RSS Feed:** `https://modaraj360.blogspot.com/feeds/posts/default?alt=rss`

---

## 1. Google Link Spam Rules (What Never To Do)

Per Google Search Essentials Spam Policies (**SpamBrain**):
- **Never** buy Fiverr/bulk backlink packages, automated directory blasts, forum signature spam, or blog comment link drops. SpamBrain neutralizes them permanently or issues a Manual Action.
- Use `rel="sponsored"` or `rel="nofollow"` on any commercial/affiliate link.

---

## 2. Highest-ROI \$0 Free Traffic & Authority Channels (No Telegram)

### A. Nabd App (تطبيق نبض) — #1 Arabic Mobile News Aggregator
- **Why:** Reaches 25M+ MENA readers in Egypt, Saudi Arabia, UAE, and Morocco via automatic RSS ingestion.
- **Readiness Checklist (All Green on Modaraj 360):**
  - Mobile Lighthouse 99–100, zero popups, zero ads during indexing ✅
  - Legal & trust pages linked in footer (`/p/360.html`, `/p/blog-page.html`, `/p/blog-page_08.html`, `/p/dmca.html`) ✅
  - RSS `<link rel="alternate" type="application/rss+xml">` in `<head>` ✅
  - Unique `1200×675` Discover match hero cards (`discover_card_generator.py`) ✅
- **Pitch Template (send to `ads@nabdapp.com` / Nabd Publisher Contact):**
  - Subject: `طلب إدراج موقع رياضي عربي في تطبيق نبض — مدرج 360`
  - Body: Site URL (`https://modaraj360.blogspot.com/`), RSS URL (`https://modaraj360.blogspot.com/feeds/posts/default?alt=rss`), brief pitch (daily match schedules, official lineups, live scores, league standings & top scorers across Egyptian League, Roshn Saudi League, Champions League, La Liga, Premier League).

### B. Pinterest Business RSS Auto-Publish (Free Visual Backlinks + Traffic)
1. Create a **Pinterest Business** account (`مدرج 360 - Modaraj 360`) and verify/claim `https://modaraj360.blogspot.com/`.
2. Connect RSS feed `https://modaraj360.blogspot.com/feeds/posts/default?alt=rss` under **Settings → Bulk create Pins / Connect RSS**.
3. Create boards: `جدول مباريات اليوم`, `ترتيب الدوريات والهدافين`, `تشكيلات المباريات`.
4. Add the Pinterest profile URL to `MODARAJ360_PINTEREST_URL` so it automatically joins JSON-LD `sameAs` + the Follow Strip.

### C. Flipboard Arabic Sports Magazines
1. Create a Flipboard account and magazines (`مباريات اليوم مباشر`, `دوري روشن والدوري المصري`).
2. Sync your Blogger RSS feed or flip daily standings & big-match previews to build recurring referral clicks and brand entity signals.

### D. Google Publisher Center (Google News & Discover)
1. Open [publishercenter.google.com](https://publishercenter.google.com/) and add `https://modaraj360.blogspot.com/`.
2. Add your RSS feed section (`https://modaraj360.blogspot.com/feeds/posts/default?alt=rss`), upload the `192×192` logo (`blogger_theme/assets/modaraj360-icon-192.png`), and publish the Publication so users can follow `مدرج 360` in Google News.

### E. WhatsApp Channel + YouTube Shorts Cross-Posting
- **WhatsApp Channel:** Post only the top 2–3 marquee matches/standings links per day 30–60 minutes before kickoff (instant direct traffic burst → positive Google Discover engagement signal). Set `MODARAJ360_WHATSAPP_URL` once created.
- **YouTube Shorts:** Cross-post your 15–30s vertical match previews from `auto_facebook_reels_publisher.py` to a YouTube channel with `modaraj360.blogspot.com` in the bio/pinned comment.

### F. Pre-Kickoff Lineup Freshness (`PATCH` T-45m)
- Re-patching the same match URL 45 minutes before kickoff when official lineups release (updating `dateModified` + switching title to `التشكيل الرسمي`) triggers Google's Query Deserves Freshness (QDF) boost at peak search volume without creating duplicate URLs.
