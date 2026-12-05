# Design: Retry Guard for Cloudflare Pages Deployment in CI

**Date:** 2026-12-05  
**Scope:** Small workflow reliability fix on `origin/main`  
**Trigger:** Run `47496821525` (`2026-12-05T08:00:06Z` / `10:02 AM` Cairo) failed solely at `Deploy to Cloudflare Pages` on a transient Cloudflare API error (`Failed to publish your Function. Got error: Unknown internal error occurred.`), while all 13 subsequent runs (`08:15Z`–`11:15Z`) passed.

---

## 1. Intent & Constraints
- Automatically retry `Deploy to Cloudflare Pages` up to **3 attempts** total when Cloudflare returns transient internal errors, and pass `--commit-dirty=true` to silence the dirty-working-tree warning.
- Still fail loudly (`exit 1`) if all 3 attempts fail so genuine outages are reported.
- Preserve existing `cloudflare/wrangler-action@v4` step fields and `if:` secret-free guards verified by `tests/test_github_workflow_syntax.py`.

---

## 2. Approaches Considered
1. **Approach 1 (Selected): 3-Attempt Retry + `--commit-dirty=true` in `.github/workflows/sync_and_publish.yml`**
   - Add `id: cf_deploy`, `continue-on-error: true`, and `--commit-dirty=true` to the primary `cloudflare/wrangler-action@v4` step, followed by `Retry Cloudflare Pages Deploy on transient failure` (`if: env.HAS_CLOUDFLARE_PAGES == 'true' && steps.cf_deploy.outcome == 'failure'`) executing up to 2 backoff retries via `npx --yes wrangler@4 pages deploy frontend/dist ... --commit-dirty=true`.
2. **Approach 2: Retry + Upload `frontend-dist` Artifact on Exhaustion** — skipped as unnecessary once git commits are already pushed.
3. **Approach 3: Monitor Only** — skipped to eliminate transient false-alarm failure emails.

---

## 3. Files Touched & Verification
- `.github/workflows/sync_and_publish.yml`
- `tests/test_github_workflow_syntax.py` (assert `cf_deploy` retry structure & `--commit-dirty=true`)
- Verify `pytest tests/test_github_workflow_syntax.py -v`, push to `origin/main`, and confirm CI run passes green.
