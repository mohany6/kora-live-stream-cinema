# Design: Decouple Facebook Publishing in CI & Graceful Error Reporting

**Date:** 2026-12-04  
**Scope:** Small focused reliability fix on `origin/main` (`44db972` base)  
**Triggering Incident:** GitHub Actions `Sync Matches, Publish to Blogger & Deploy Stream Cinema` failed continuously from `2026-12-04T14:30:06Z` (`47354594890`) through `20:15:06Z` (`47416657119`) on `Publish daily match & results posters to Facebook Page` (`RuntimeError: Facebook photo upload failed: Cannot call API for app 1913095386513735 on behalf of user 1134343539373167`), blocking downstream `git commit/push`, frontend build, and Cloudflare Pages deployment.

---

## 1. Intent & Goals

- **Primary Goal:** Keep the core match-sync pipeline (`export_static_streams.py`, `auto_blogger_publisher.py`, git commit/push, Vite build, and Cloudflare Pages deployment) green and uninterrupted even when Meta Graph API rejects a Facebook token or rate-limits a call.
- **Secondary Goal:** Surface clear, actionable Facebook failure diagnostics in GitHub Actions logs (`::warning::`) and Job Summary (`$GITHUB_STEP_SUMMARY`) instead of silent failure or whole-pipeline crashes.
- **Safety Constraint:** Implement and push from a clean branch/worktree based directly on `origin/main` (`44db972`) so none of `origin/main`'s Facebook Posters, Remotion Reels, Telegram, or SEO commits are overwritten by the stale local `4b7d3c7` checkout.

### Non-Goals & Anti-Goals
- **Non-Goal:** Automatically rotating `FB_PAGE_ACCESS_TOKEN` or modifying Meta App `1913095386513735` settings (requires user action in Meta Developer Console / GitHub Secrets).
- **Anti-Goal:** Silently ignoring errors with opaque `|| true`, or breaking existing `pytest` contracts that expect `RuntimeError` on direct calls without `--soft-fail`.

---

## 2. Approaches Considered

1. **Approach 1 (Selected): Decouple social steps in CI + graceful Facebook failure reporting**
   - Add `continue-on-error: true` + step IDs (`fb_posters`, `fb_reels`) and a dedicated summary step in `.github/workflows/sync_and_publish.yml` so Facebook API failures emit a prominent GitHub warning & `$GITHUB_STEP_SUMMARY` banner without blocking `Commit and push`, `Build`, or `Deploy to Cloudflare Pages`.
   - Add `--soft-fail` CLI support to `scripts/auto_facebook_publisher.py` and `scripts/auto_facebook_reels_publisher.py` so partial failures catch `RuntimeError`, continue processing non-failing items/report cleanly, print structured diagnostics, and exit `0` only when `--soft-fail` is explicitly passed (preserving strict default behavior for direct runs and unit tests).
   - *Trade-off:* Slightly more code (~50 lines across 2 scripts + workflow YAML + unit tests), but gives complete observability and clean CI status.

2. **Approach 2: Minimal Workflow Hotfix Only (`|| true` / `continue-on-error: true`)**
   - Change only `.github/workflows/sync_and_publish.yml`.
   - *Why skipped:* Less structured error reporting; batch loops inside `auto_facebook_publisher.py` still abort on first post error instead of finishing gracefully.

3. **Approach 3: Keep Workflow Strict & Fix Only Meta App / GitHub Secret**
   - Rotate token without CI changes.
   - *Why skipped:* Leaves Cloudflare Pages & Blogger deployments permanently vulnerable to any future Meta API outage or token expiry.

---

## 3. Architectural Changes (on `origin/main` worktree)

1. **`origin/main:.github/workflows/sync_and_publish.yml`**
   - Give Facebook steps `id: fb_posters` and `id: fb_reels` with `continue-on-error: true` and pass `--soft-fail` (while still checking `outcome == 'failure'` or structured warning output).
   - Add a `Report social publishing warnings` (`if: always()`) step writing explicit remediation instructions to `$GITHUB_STEP_SUMMARY` and `::warning::` whenever either step reports API/auth failure (e.g., `FB_PAGE_ACCESS_TOKEN` / App `1913095386513735` authorization).
2. **`origin/main:scripts/auto_facebook_publisher.py`**
   - Add `--soft-fail` CLI flag + optional `soft_fail: bool = False` in `run_facebook_publisher(...)`.
   - When `soft_fail=True`, catch `RuntimeError` per post (`_run_single_facebook_post` / `_run_trending_matches_posts`), record `errors`, print `::warning title=Facebook Publisher Warning::...`, and return a structured result (`ok: False`, `soft_failed: True`, `errors: [...]`) cleanly with exit code `0`. When `soft_fail=False` (default), preserve strict `RuntimeError` propagation.
3. **`origin/main:scripts/auto_facebook_reels_publisher.py`**
   - Mirror the exact same `--soft-fail` / `soft_fail: bool = False` behavior per Reel inside `run_facebook_reels_publisher(...)`.
4. **Tests (`origin/main:tests/`)**
   - Update `tests/test_github_workflow_syntax.py` to assert Facebook step decoupling (`continue-on-error` + summary step) while passing all existing workflow assertions.
   - Add `--soft-fail` unit tests in `tests/test_facebook_publisher.py` and `tests/test_facebook_reels_publisher.py`.

---

## 4. Verification Criteria

- `pytest tests/test_github_workflow_syntax.py tests/test_facebook_publisher.py tests/test_facebook_reels_publisher.py -v` passes 100%.
- Changes committed cleanly onto a worktree branched from `origin/main` and pushed to `origin/main`.
- Triggering `gh workflow run sync_and_publish.yml` succeeds end-to-end on GitHub Actions (Cloudflare Pages deploys cleanly even while Meta token awaits rotation).
