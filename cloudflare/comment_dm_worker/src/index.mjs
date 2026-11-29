/**
 * Cloudflare Worker for Facebook Page Webhooks & Comment-to-DM Private Replies.
 * 
 * Securely receives Meta `pages_feed` webhook events, validates HMAC-SHA256 signatures,
 * detects Arabic football engagement triggers, and dispatches private inbox replies.
 * 
 * Safety Gate: FB_PRIVATE_REPLIES_ENABLED must be explicitly set to "true" in wrangler.toml
 * or Cloudflare Dashboard variables to dispatch live Graph API calls. Otherwise, operates
 * in dry-run mode for testing and Meta App Review sandbox compliance.
 */

export const ARABIC_TRIGGERS = [
  "لايف",
  "مباشر",
  "رابط",
  "التشكيل",
  "بث",
  "ملخص",
  "لينك",
  "شاهد",
  "القنوات",
  "كورة",
  "الماتش",
  "ماتش",
];

export const DEFAULT_DM_REPLY =
  "أهلاً بك في كورة لايف! ⚽ تم إرسال رابط البث المباشر والتشكيلة الرسمية عبر رسائل الصفحة الخاصة. نتمنى لك مشاهدة ممتعة!";

/**
 * Verify Meta X-Hub-Signature-256 header using Web Crypto HMAC-SHA256.
 */
export async function verifyMetaSignature(payloadText, signatureHeader, appSecret) {
  if (!signatureHeader || !appSecret) {
    return false;
  }
  const parts = signatureHeader.split("=");
  if (parts.length !== 2 || parts[0] !== "sha256") {
    return false;
  }
  const expectedHex = parts[1];

  const encoder = new TextEncoder();
  const keyData = encoder.encode(appSecret);
  const cryptoKey = await crypto.subtle.importKey(
    "raw",
    keyData,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );

  const sigBuffer = await crypto.subtle.sign("HMAC", cryptoKey, encoder.encode(payloadText));
  const hexBytes = Array.from(new Uint8Array(sigBuffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");

  return hexBytes === expectedHex;
}

/**
 * Check if the fan's comment message contains any Arabic live-stream intent triggers.
 */
export function matchesArabicTrigger(text) {
  if (!text || typeof text !== "string") {
    return false;
  }
  const clean = text.toLowerCase();
  return ARABIC_TRIGGERS.some((trig) => clean.includes(trig));
}

/**
 * Process a single comment feed change event.
 */
export async function handleCommentEvent(commentVal, env) {
  const commentId = commentVal.comment_id || commentVal.id;
  const senderId = commentVal.from?.id;
  const pageId = env.FB_PAGE_ID;

  // 1. Skip comments authored by the Page itself
  if (senderId && pageId && senderId === pageId) {
    return { skipped: true, reason: "own_page_comment", commentId };
  }

  // 2. Only process add verbs
  if (commentVal.verb && commentVal.verb !== "add") {
    return { skipped: true, reason: "unsupported_verb", verb: commentVal.verb };
  }

  // 3. Match fan intent triggers
  const message = commentVal.message || "";
  if (!matchesArabicTrigger(message)) {
    return { skipped: true, reason: "no_trigger_match", commentId };
  }

  // 4. KV Deduplication check (if KV bound)
  if (env.COMMENT_DM_DEDUP && commentId) {
    const seen = await env.COMMENT_DM_DEDUP.get(`dm_${commentId}`);
    if (seen) {
      return { skipped: true, reason: "already_replied", commentId };
    }
  }

  // 5. Check Feature Flag Gate
  const isEnabled = String(env.FB_PRIVATE_REPLIES_ENABLED || "").toLowerCase() === "true";
  if (!isEnabled) {
    return {
      ok: true,
      dry_run: true,
      commentId,
      senderId,
      message,
      reason: "private_replies_disabled",
    };
  }

  // 6. Live Meta Graph API Private Reply Dispatch
  const apiUrl = `https://graph.facebook.com/v25.0/${pageId}/messages`;
  const replyText = env.DM_REPLY_TEXT || DEFAULT_DM_REPLY;

  const resp = await fetch(apiUrl, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${env.FB_PAGE_ACCESS_TOKEN}`,
    },
    body: JSON.stringify({
      recipient: { comment_id: commentId },
      message: { text: replyText },
    }),
  });

  const resData = await resp.json().catch(() => ({}));
  if (resp.ok && env.COMMENT_DM_DEDUP && commentId) {
    await env.COMMENT_DM_DEDUP.put(`dm_${commentId}`, "sent", { expirationTtl: 86400 * 7 });
  }

  return {
    ok: resp.ok,
    status: resp.status,
    commentId,
    resData,
  };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // GET /webhook: Meta Webhook Verification
    if (request.method === "GET" && url.pathname === "/webhook") {
      const mode = url.searchParams.get("hub.mode");
      const token = url.searchParams.get("hub.verify_token");
      const challenge = url.searchParams.get("hub.challenge");

      if (mode === "subscribe" && token === env.META_VERIFY_TOKEN) {
        return new Response(challenge, { status: 200, headers: { "Content-Type": "text/plain" } });
      }
      return new Response("Forbidden", { status: 403 });
    }

    // POST /webhook: Feed Events
    if (request.method === "POST" && url.pathname === "/webhook") {
      const bodyText = await request.text();

      // Signature verification if secret configured
      if (env.META_APP_SECRET) {
        const sig = request.headers.get("X-Hub-Signature-256");
        const valid = await verifyMetaSignature(bodyText, sig, env.META_APP_SECRET);
        if (!valid) {
          return new Response("Invalid signature", { status: 401 });
        }
      }

      let payload;
      try {
        payload = JSON.parse(bodyText);
      } catch {
        return new Response("Bad JSON", { status: 400 });
      }

      const results = [];
      const entries = Array.isArray(payload.entry) ? payload.entry : [];
      for (const entry of entries) {
        const changes = Array.isArray(entry.changes) ? entry.changes : [];
        for (const change of changes) {
          if (change.field === "feed" && change.value) {
            const res = await handleCommentEvent(change.value, env);
            results.push(res);
          }
        }
      }

      const isDryRun = String(env.FB_PRIVATE_REPLIES_ENABLED || "").toLowerCase() !== "true";
      return new Response(
        JSON.stringify({
          ok: true,
          dry_run: isDryRun,
          processed: results.length,
          results,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    }

    return new Response("Not Found", { status: 404 });
  },
};
