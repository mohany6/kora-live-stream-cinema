/**
 * Kora Live — Cloudflare Worker 15-Minute Cron Trigger for GitHub Actions.
 *
 * Replaces unreliable GitHub Actions free-tier `on.schedule` crons with
 * exact-minute Cloudflare Cron Triggers calling `workflow_dispatch`.
 */

export async function dispatchGitHubWorkflow(env, fetchFn = fetch) {
  const token = String(env?.GITHUB_PAT || "").trim();
  const owner = String(env?.GITHUB_OWNER || "mohany6").trim();
  const repo = String(env?.GITHUB_REPO || "kora-live-stream-cinema").trim();
  const workflow = String(env?.GITHUB_WORKFLOW || "sync_live_matches_only.yml").trim();
  const ref = String(env?.GITHUB_REF || "main").trim();

  if (!token) {
    const err = { ok: false, event: "dispatch_skipped", reason: "missing_GITHUB_PAT" };
    console.error(JSON.stringify(err));
    return err;
  }

  const url = `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/dispatches`;
  const resp = await fetchFn(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "kora-live-github-cron-worker",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref }),
  });

  if (resp.status === 204 || resp.ok) {
    const ok = { ok: true, event: "workflow_dispatched", status: resp.status, repo: `${owner}/${repo}`, workflow, ref };
    console.log(JSON.stringify(ok));
    return ok;
  }

  const body = await resp.text().catch(() => "");
  const fail = {
    ok: false,
    event: "dispatch_failed",
    status: resp.status,
    repo: `${owner}/${repo}`,
    workflow,
    detail: body.slice(0, 300),
  };
  console.error(JSON.stringify(fail));
  return fail;
}

export default {
  async scheduled(controller, env, ctx) {
    console.log(
      JSON.stringify({
        event: "cron_tick",
        cron: controller?.cron || "*/15 * * * *",
        scheduledTime: controller?.scheduledTime || Date.now(),
      })
    );
    const task = dispatchGitHubWorkflow(env);
    if (ctx && typeof ctx.waitUntil === "function") {
      ctx.waitUntil(task);
    } else {
      await task;
    }
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        ok: true,
        worker: "kora-live-github-cron",
        cron: "*/15 * * * *",
        configured: Boolean(String(env?.GITHUB_PAT || "").trim()),
      });
    }
    return Response.json({ ok: false, error: "not_found" }, { status: 404 });
  },
};
