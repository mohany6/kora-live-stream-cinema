import test from "node:test";
import assert from "node:assert/strict";
import worker, { dispatchGitHubWorkflow } from "../src/index.mjs";

test("dispatchGitHubWorkflow sends valid POST to GitHub Actions workflow_dispatch API", async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return new Response(null, { status: 204 });
  };

  const res = await dispatchGitHubWorkflow(
    {
      GITHUB_PAT: "ghp_test_token_123",
      GITHUB_OWNER: "mohany6",
      GITHUB_REPO: "kora-live-stream-cinema",
      GITHUB_WORKFLOW: "sync_and_publish.yml",
      GITHUB_REF: "main",
    },
    fakeFetch
  );

  assert.equal(res.ok, true);
  assert.equal(res.status, 204);
  assert.equal(calls.length, 1);
  assert.equal(
    calls[0].url,
    "https://api.github.com/repos/mohany6/kora-live-stream-cinema/actions/workflows/sync_and_publish.yml/dispatches"
  );
  assert.equal(calls[0].init.method, "POST");
  assert.equal(calls[0].init.headers.Authorization, "Bearer ghp_test_token_123");
  assert.deepEqual(JSON.parse(calls[0].init.body), { ref: "main" });
});

test("dispatchGitHubWorkflow fails safely when GITHUB_PAT is missing", async () => {
  let called = false;
  const res = await dispatchGitHubWorkflow({}, async () => {
    called = true;
    return new Response(null, { status: 204 });
  });
  assert.equal(res.ok, false);
  assert.equal(res.reason, "missing_GITHUB_PAT");
  assert.equal(called, false);
});

test("dispatchGitHubWorkflow reports non-2xx GitHub API errors cleanly", async () => {
  const res = await dispatchGitHubWorkflow(
    { GITHUB_PAT: "ghp_bad" },
    async () => new Response("Bad credentials", { status: 401 })
  );
  assert.equal(res.ok, false);
  assert.equal(res.status, 401);
  assert.match(res.detail, /Bad credentials/);
});

test("GET /health returns 200 JSON status without leaking secrets", async () => {
  const resp = await worker.fetch(new Request("https://cron.example.com/health"), {
    GITHUB_PAT: "secret_should_not_appear",
  });
  assert.equal(resp.status, 200);
  const body = await resp.json();
  assert.equal(body.ok, true);
  assert.equal(body.configured, true);
  assert.equal(JSON.stringify(body).includes("secret_should_not_appear"), false);
});
