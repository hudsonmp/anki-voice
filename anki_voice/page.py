"""Setup page. Kept in Python so serverless bundling always includes it."""

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Linglong · voice Anki in ChatGPT</title>
<style>
  :root { --fg:#1b1b1b; --muted:#666; --line:#e4e1da; --bg:#faf8f3; --accent:#1f6f50; --warn:#8a4b00; }
  @media (prefers-color-scheme: dark) {
    :root { --fg:#ecebe8; --muted:#a3a29e; --line:#33322f; --bg:#171715; --accent:#5fc79c; --warn:#e0a45a; }
  }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--fg);
         font:16px/1.5 ui-sans-serif, -apple-system, "Segoe UI", system-ui, sans-serif; }
  main { max-width:560px; margin:0 auto; padding:40px 20px 80px; }
  h1 { font-size:28px; margin:0 0 4px; letter-spacing:-0.02em; }
  .sub { color:var(--muted); margin:0 0 28px; }
  ol.steps { padding:0; margin:0; list-style:none; counter-reset:s; }
  ol.steps > li { counter-increment:s; border-top:1px solid var(--line); padding:20px 0 20px 40px; position:relative; }
  ol.steps > li::before { content:counter(s); position:absolute; left:0; top:20px; width:26px; height:26px;
         border-radius:50%; border:1.5px solid var(--fg); display:grid; place-items:center; font-size:13px; font-weight:600; }
  h2 { font-size:17px; margin:0 0 8px; }
  label { display:block; font-size:14px; color:var(--muted); margin:10px 0 4px; }
  input { width:100%; padding:11px 12px; font:inherit; color:var(--fg); background:transparent;
          border:1px solid var(--line); border-radius:8px; }
  input:focus { outline:2px solid var(--accent); outline-offset:-1px; }
  button { margin-top:14px; padding:11px 16px; font:inherit; font-weight:600; border:0; border-radius:8px;
           background:var(--fg); color:var(--bg); cursor:pointer; }
  button:disabled { opacity:.5; cursor:wait; }
  .small { font-size:14px; color:var(--muted); }
  .err { color:#c0392b; font-size:14px; margin-top:8px; }
  .url { display:flex; gap:8px; margin-top:8px; }
  .url input { font:13px ui-monospace, SFMono-Regular, Menlo, monospace; }
  .url button { margin:0; white-space:nowrap; }
  .warn { border-left:3px solid var(--warn); padding:2px 0 2px 12px; margin:24px 0 0; font-size:14px; color:var(--muted); }
  ul { margin:6px 0; padding-left:20px; } li { margin:3px 0; }
  details { margin-top:24px; font-size:14px; } summary { cursor:pointer; color:var(--muted); }
  pre { white-space:pre-wrap; font:12px/1.45 ui-monospace, Menlo, monospace; background:rgba(127,127,127,.08);
        padding:12px; border-radius:8px; max-height:320px; overflow:auto; }
  code { font:13px ui-monospace, Menlo, monospace; }
  .hidden { display:none; }
</style>
</head>
<body>
<main>
  <h1>Linglong</h1>
  <p class="sub">Review your Anki cards out loud with ChatGPT voice. Ratings sync back to AnkiWeb, so your phone and computer stay up to date. Nothing needs to stay on.</p>

  <ol class="steps">
    <li>
      <h2>Connect AnkiWeb</h2>
      <form id="f">
        <label for="u">AnkiWeb email</label>
        <input id="u" type="email" autocomplete="username" required>
        <label for="p">AnkiWeb password</label>
        <input id="p" type="password" autocomplete="current-password" required>
        <details style="margin-top:10px"><summary>Self-hosted sync server (optional)</summary>
          <label for="e">Sync server URL</label>
          <input id="e" type="url" placeholder="https://your-sync-server.example/">
        </details>
        <button id="go" type="submit">Make my link</button>
        <div id="err" class="err"></div>
      </form>
      <p class="small">Your password is used once to get a sync key and is not stored. The key is encrypted inside your personal link, so treat the link like a password.</p>
    </li>
    <li>
      <h2>Copy your link</h2>
      <div id="none" class="small">Appears after step 1.</div>
      <div id="out" class="url hidden">
        <input id="link" readonly>
        <button id="copy" type="button">Copy</button>
      </div>
    </li>
    <li>
      <h2>Add it to ChatGPT (once, on a computer)</h2>
      <ul>
        <li>On chatgpt.com open <b>Settings</b> and find <b>Apps</b> (may be called Plugins or Connectors), then <b>Advanced settings</b>. Turn on <b>Developer mode</b>. Needs a paid plan.</li>
        <li>Choose <b>Create app</b>. Name: <code>Linglong</code>. URL: your link. Authentication: <b>No authentication</b>. Tick the trust box and create.</li>
      </ul>
    </li>
    <li>
      <h2>Review by voice on your phone</h2>
      <ul>
        <li>In the ChatGPT app, start a chat, tap <b>+</b> and turn on <b>Linglong</b>.</li>
        <li>Tap the voice button and say “quiz me on <i>deck name</i>.”</li>
        <li>The review rules load automatically. You don't paste a prompt.</li>
      </ul>
    </li>
  </ol>

  <p class="warn">Unofficial. AnkiWeb's terms don't allow third-party clients, so AnkiWeb could suspend sync for your account. Your cards stay on your devices either way. This server never uploads over your collection: if AnkiWeb asks for a full upload, it stops.</p>

  <details><summary>If ChatGPT ignores the rules, paste this into a ChatGPT Project's instructions</summary>
    <pre>{{PROMPT}}</pre>
  </details>
  <p class="small" style="margin-top:24px">Open source: <a href="https://github.com/hudsonmp/anki-voice">github.com/hudsonmp/anki-voice</a></p>
</main>
<script>
const $ = (id) => document.getElementById(id);
$("f").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("err").textContent = ""; $("go").disabled = true; $("go").textContent = "Connecting…";
  try {
    const r = await fetch("/api/connect", { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ username: $("u").value, password: $("p").value, endpoint: $("e").value || null }) });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "Something went wrong.");
    $("link").value = j.mcp_url; $("none").classList.add("hidden"); $("out").classList.remove("hidden");
    $("p").value = "";
  } catch (e) { $("err").textContent = e.message; }
  finally { $("go").disabled = false; $("go").textContent = "Make my link"; }
});
$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText($("link").value);
  $("copy").textContent = "Copied"; setTimeout(() => ($("copy").textContent = "Copy"), 1500);
});
</script>
</body>
</html>
"""
