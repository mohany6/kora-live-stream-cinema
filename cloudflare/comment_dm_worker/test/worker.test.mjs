import test from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import worker, {
  verifyMetaSignature,
  matchesArabicTrigger,
  handleCommentEvent,
} from "../src/index.mjs";

test("GET /webhook returns challenge when verify token matches", async () => {
  const env = { META_VERIFY_TOKEN: "secret_verify_123" };
  const req = new Request("https://worker.local/webhook?hub.mode=subscribe&hub.verify_token=secret_verify_123&hub.challenge=test_challenge_code");
  const res = await worker.fetch(req, env);

  assert.equal(res.status, 200);
  const text = await res.text();
  assert.equal(text, "test_challenge_code");
});

test("GET /webhook returns 403 when verify token is wrong", async () => {
  const env = { META_VERIFY_TOKEN: "secret_verify_123" };
  const req = new Request("https://worker.local/webhook?hub.mode=subscribe&hub.verify_token=wrong_token&hub.challenge=test_challenge_code");
  const res = await worker.fetch(req, env);

  assert.equal(res.status, 403);
});

test("verifyMetaSignature accepts valid HMAC-SHA256 and rejects tampered", async () => {
  const secret = "test_app_secret";
  const body = JSON.stringify({ entry: [] });
  const hmac = crypto.createHmac("sha256", secret).update(body).digest("hex");
  const validSig = `sha256=${hmac}`;

  const isValid = await verifyMetaSignature(body, validSig, secret);
  assert.equal(isValid, true);

  const isInvalid = await verifyMetaSignature(body, "sha256=wronghex123", secret);
  assert.equal(isInvalid, false);
});

test("matchesArabicTrigger accurately identifies fan intent keywords", () => {
  assert.equal(matchesArabicTrigger("ممكن رابط الماتش يا كابتن؟"), true);
  assert.equal(matchesArabicTrigger("لايف لو سمحت"), true);
  assert.equal(matchesArabicTrigger("لينك البث المباشر"), true);
  assert.equal(matchesArabicTrigger("فين التشكيل؟"), true);
  assert.equal(matchesArabicTrigger("صباح الخير بالتوفيق"), false);
});

test("POST /webhook dry_run mode when FB_PRIVATE_REPLIES_ENABLED is false", async () => {
  const env = {
    META_APP_SECRET: "sec",
    FB_PAGE_ID: "1392473260626895",
    FB_PRIVATE_REPLIES_ENABLED: "false",
    FB_PAGE_ACCESS_TOKEN: "fake_token",
  };

  const payload = {
    object: "page",
    entry: [
      {
        id: "1392473260626895",
        changes: [
          {
            field: "feed",
            value: {
              item: "comment",
              verb: "add",
              comment_id: "comm_999",
              from: { id: "user_111", name: "Ahmed" },
              message: "ممكن رابط البث المباشر؟",
            },
          },
        ],
      },
    ],
  };

  const bodyStr = JSON.stringify(payload);
  const hmac = crypto.createHmac("sha256", env.META_APP_SECRET).update(bodyStr).digest("hex");

  const req = new Request("https://worker.local/webhook", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Hub-Signature-256": `sha256=${hmac}`,
    },
    body: bodyStr,
  });

  const res = await worker.fetch(req, env);
  assert.equal(res.status, 200);
  const json = await res.json();
  assert.equal(json.ok, true);
  assert.equal(json.dry_run, true);
  assert.equal(json.processed, 1);
});

test("handleCommentEvent skips comments authored by the Page itself", async () => {
  const env = {
    FB_PAGE_ID: "1392473260626895",
    FB_PRIVATE_REPLIES_ENABLED: "true",
  };

  const pageComment = {
    item: "comment",
    verb: "add",
    comment_id: "comm_self",
    from: { id: "1392473260626895", name: "Kora Live" },
    message: "رابط البث في أول تعليق",
  };

  const result = await handleCommentEvent(pageComment, env);
  assert.equal(result.skipped, true);
  assert.equal(result.reason, "own_page_comment");
});
