/**
 * SJSU parking feed proxy — Cloudflare Worker.
 *
 * Why this exists: sjsuparkingstatus.sjsu.edu almost certainly doesn't send
 * Access-Control-Allow-Origin headers (it wasn't built for cross-origin
 * fetching), so a browser fetch straight from your page will be blocked by
 * CORS. The public proxies in parking-data.js (corsproxy.io,
 * allorigins.win) are a stopgap for that, but they're third-party services
 * you don't control — rate limits, downtime, or the target server blocking
 * their IP ranges can all make them fail. A worker you deploy yourself does
 * the fetch server-side, where CORS doesn't apply, and hands your page back
 * a clean response with the right headers. It's also just faster (no
 * chained proxy calls) and one less point of failure outside your control.
 *
 * DEPLOY via Wrangler CLI (takes about 5 minutes, free tier is enough):
 * Cloudflare's dashboard now pushes new Workers toward the CLI instead of
 * the old in-browser "Quick Edit" flow, so use Wrangler:
 * 1. In a terminal, make a new folder for this worker and put two files in
 *    it: this file (keep the name cloudflare-worker-proxy.js) and
 *    wrangler.toml (delivered alongside this file — it just points
 *    Wrangler at this file as the worker's entry point).
 * 2. From inside that folder, log in (opens a browser to authorize):
 *      npx wrangler login
 * 3. Deploy:
 *      npx wrangler deploy
 *    (npx downloads Wrangler on the fly — no global install needed. First
 *    run may ask a couple of setup questions; defaults are fine.)
 * 4. Wrangler prints the deployed URL when it finishes, e.g.
 *    https://sjsu-parking-proxy.<your-subdomain>.workers.dev — copy it.
 * 5. In parking-data.js, paste that URL into WORKER_PROXY_URL near the top
 *    of the file. That's the only change needed there — once it's set, the
 *    direct request and the public proxy fallbacks are skipped
 *    automatically in favor of this worker.
 *
 * To change anything later (this file or wrangler.toml), just edit and run
 * `npx wrangler deploy` again from that same folder.
 */

const TARGET_URLS = [
  // Tried first: sjsuparkingstatus.sjsu.edu's HTTPS certificate fails
  // Cloudflare's strict TLS validation for server-to-server requests
  // (confirmed via a 526 "Invalid SSL Certificate" response), even though
  // it loads fine in a browser — browsers silently tolerate certificate
  // problems (e.g. a missing intermediate certificate in the chain) that
  // stricter validators like Cloudflare's edge reject outright. Plain HTTP
  // has no TLS handshake at all, so it sidesteps that entirely if the
  // server accepts it.
  "http://sjsuparkingstatus.sjsu.edu/GarageStatusPlain",
  "https://sjsuparkingstatus.sjsu.edu/GarageStatusPlain",
];

export default {
  async fetch(request) {
    if (request.method === "OPTIONS") {
      return new Response(null, { headers: corsHeaders() });
    }

    let lastBadResponse = null;
    let lastError = null;

    for (const target of TARGET_URLS) {
      try {
        const upstream = await fetch(target, {
          // Look like a normal browser request in case the site's WAF/CDN
          // (e.g. Cloudflare, Akamai) blocks requests with no user-agent.
          headers: {
            "User-Agent":
              "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
          },
          cf: { cacheTtl: 30, cacheEverything: true },
        });

        if (upstream.ok) {
          const body = await upstream.text();
          return new Response(body, {
            status: upstream.status,
            headers: {
              ...corsHeaders(),
              "Content-Type": upstream.headers.get("Content-Type") || "text/html; charset=utf-8",
            },
          });
        }

        lastBadResponse = { target, status: upstream.status };
      } catch (err) {
        lastError = { target, message: err.message };
      }
    }

    // Neither http:// nor https:// worked — report exactly what happened
    // with each, rather than a single swallowed error.
    const detail = lastBadResponse
      ? `${lastBadResponse.target} -> HTTP ${lastBadResponse.status}`
      : lastError
      ? `${lastError.target} -> ${lastError.message}`
      : "no targets attempted";

    return new Response(`Upstream fetch failed for all target URLs. Last result: ${detail}`, {
      status: 502,
      headers: corsHeaders(),
    });
  },
};

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  };
}