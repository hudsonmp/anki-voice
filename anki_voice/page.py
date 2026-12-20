"""Setup page. Kept in Python so serverless bundling always includes it.

Placeholders filled by main.py:
  {{PROMPT}}        escaped review instructions (fallback copy)
  {{HERO_BG}}       CSS background-image for the hero photo, or "none"
  {{PORTRAIT}}      <img> of Ling Long, or a sticker fallback
"""

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Linglong: talk to your flashcards</title>
<meta name="description" content="Review your Anki cards out loud with ChatGPT or Claude. Linglong grades you. He is not nice.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bagel+Fat+One&display=swap" rel="stylesheet">
<style>
  :root {
    --red:#ff3b30; --orange:#ff9500; --yellow:#ffd60a; --green:#30d158; --blue:#0a84ff; --purple:#bf5af2;
    --ink:#000; --paper:#fff;
    --display:"Bagel Fat One", "Arial Rounded MT Bold", system-ui, sans-serif;
    --body:"Atkinson Hyperlegible", ui-sans-serif, system-ui, sans-serif;
  }
  * { box-sizing:border-box; }
  html { scroll-behavior:smooth; }
  body { margin:0; color:var(--ink); background:var(--paper); font:17px/1.55 var(--body); }

  /* ---------- hero: the whole first screen ---------- */
  .hero {
    position:relative; min-height:100vh; min-height:100svh; overflow:hidden;
    display:flex; flex-direction:column; align-items:center; justify-content:center; gap:18px;
    padding:max(28px, env(safe-area-inset-top)) 20px 96px;
    background-color:var(--yellow);
    background-image:{{HERO_BG}},
      repeating-linear-gradient(-28deg, var(--red) 0 44px, var(--orange) 44px 88px, var(--yellow) 88px 132px,
        var(--green) 132px 176px, var(--blue) 176px 220px, var(--purple) 220px 264px);
    background-size:cover, auto; background-position:center 20%, 0 0;
  }
  .hero .top { display:flex; flex-direction:column; align-items:center; gap:14px; }
  /* photo mode: rainbow band on top, photo below it so the face sits between headline and polaroid */
  .hero.photo { justify-content:space-between; padding-bottom:92px;
    background-size:auto 100%, auto; background-position:center top 21svh, 0 0; background-repeat:no-repeat, repeat; }
  .hero.photo h1.name { font-size:clamp(56px, min(19vw, 13svh), 168px); }
  .hero.photo .polaroid { width:min(34vw, 170px); }
  @media (min-width:900px) { .hero.photo .duo { max-width:900px; justify-content:space-between; } }
  .tag {
    background:var(--paper); border:3px solid var(--ink); border-radius:999px; padding:6px 16px;
    font-weight:700; font-size:15px; transform:rotate(-3deg); box-shadow:4px 4px 0 var(--ink);
  }
  h1.name {
    margin:0; font:400 clamp(64px, 19vw, 168px)/0.9 var(--display); letter-spacing:-0.01em;
    transform:rotate(-5deg); display:flex; flex-wrap:nowrap;
    -webkit-text-stroke:3px var(--ink); paint-order:stroke fill;
    filter:drop-shadow(5px 6px 0 var(--ink));
  }
  h1.name span:nth-child(6n+1){color:var(--red)}    h1.name span:nth-child(6n+2){color:var(--orange)}
  h1.name span:nth-child(6n+3){color:var(--yellow)} h1.name span:nth-child(6n+4){color:var(--green)}
  h1.name span:nth-child(6n+5){color:var(--blue)}   h1.name span:nth-child(6n+6){color:var(--purple)}
  .duo { display:flex; align-items:center; gap:14px; max-width:520px; width:100%; justify-content:center; }
  .polaroid {
    flex:0 0 auto; width:min(40vw, 190px); background:var(--paper); padding:8px 8px 26px;
    border:3px solid var(--ink); transform:rotate(4deg); box-shadow:6px 6px 0 var(--purple);
    position:relative;
  }
  .polaroid img { display:block; width:100%; aspect-ratio:4/5; object-fit:cover; background:#ddd; }
  .polaroid .fallback { aspect-ratio:4/5; display:grid; place-items:center; text-align:center;
         font:400 22px/1.1 var(--display); background:var(--green); padding:8px; }
  .polaroid figcaption { position:absolute; bottom:4px; left:0; right:0; text-align:center; font-size:13px; font-weight:700; }
  button.bubble {
    all:unset; cursor:pointer; position:relative; background:var(--paper); border:3px solid var(--ink);
    border-radius:22px; padding:14px 16px; font:700 18px/1.3 var(--body); max-width:260px;
    box-shadow:5px 5px 0 var(--blue); transform:rotate(-2deg);
  }
  button.bubble::after { content:""; position:absolute; left:-15px; bottom:22px; border:12px solid transparent;
         border-right:16px solid var(--ink); border-left:0; }
  button.bubble small { display:block; font-weight:400; font-size:13px; margin-top:6px; color:#444; }
  button.bubble:focus-visible { outline:4px solid var(--blue); outline-offset:4px; }
  .pitch {
    background:var(--paper); border:3px solid var(--ink); padding:12px 16px; max-width:430px;
    text-align:center; font-size:18px; box-shadow:5px 5px 0 var(--red); transform:rotate(1deg);
  }
  a.down {
    position:absolute; bottom:max(22px, env(safe-area-inset-bottom)); left:50%; transform:translateX(-50%);
    display:flex; align-items:center; gap:8px; text-decoration:none; color:var(--ink);
    background:var(--yellow); border:3px solid var(--ink); border-radius:999px; padding:10px 20px;
    font-weight:700; box-shadow:4px 4px 0 var(--ink);
  }
  a.down svg { animation:bob 1.4s ease-in-out infinite; }
  @keyframes bob { 50% { transform:translateY(4px); } }
  @media (prefers-reduced-motion: reduce) { a.down svg { animation:none; } html { scroll-behavior:auto; } }

  /* ---------- setup ---------- */
  .setup { padding:56px 20px 72px; background:
      linear-gradient(90deg, var(--red), var(--orange), var(--yellow), var(--green), var(--blue), var(--purple)) top/100% 10px no-repeat,
      var(--paper); }
  .wrap { max-width:600px; margin:0 auto; }
  h2 { font:400 clamp(34px, 8vw, 46px)/1 var(--display); margin:0 0 6px; }
  .lede { margin:0 0 26px; color:#333; }
  .toggle { display:grid; grid-template-columns:1fr 1fr; border:3px solid var(--ink); border-radius:16px;
            overflow:hidden; box-shadow:5px 5px 0 var(--ink); margin-bottom:30px; }
  .toggle input { position:absolute; opacity:0; pointer-events:none; }
  .toggle label { text-align:center; padding:14px 8px; font-weight:700; font-size:18px; cursor:pointer; background:var(--paper); }
  .toggle label + input + label { border-left:3px solid var(--ink); }
  #pick-chatgpt:checked + label { background:var(--green); }
  #pick-claude:checked + label { background:var(--orange); }
  .toggle input:focus-visible + label { outline:4px solid var(--blue); outline-offset:-6px; }
  body:not(.claude) .only-claude, body.claude .only-chatgpt { display:none; }

  ol.steps { list-style:none; margin:0; padding:0; counter-reset:s; }
  ol.steps > li { counter-increment:s; position:relative; padding:0 0 30px 58px; }
  ol.steps > li::before {
    content:counter(s); position:absolute; left:0; top:-2px; width:42px; height:42px; display:grid; place-items:center;
    font:400 22px/1 var(--display); border:3px solid var(--ink); border-radius:50%; background:var(--yellow);
  }
  ol.steps > li:nth-child(2)::before { background:var(--green); }
  ol.steps > li:nth-child(3)::before { background:var(--blue); color:var(--paper); }
  ol.steps > li:nth-child(4)::before { background:var(--purple); color:var(--paper); }
  h3 { font-size:21px; margin:4px 0 10px; }
  .card { border:3px solid var(--ink); border-radius:14px; padding:16px; background:var(--paper); box-shadow:5px 5px 0 var(--ink); }
  label.f { display:block; font-weight:700; font-size:15px; margin:12px 0 4px; }
  label.f:first-child { margin-top:0; }
  input.t { width:100%; padding:12px; font:inherit; border:3px solid var(--ink); border-radius:10px; background:var(--paper); color:var(--ink); }
  input.t:focus { outline:4px solid var(--blue); outline-offset:1px; }
  .btn { display:inline-block; margin-top:14px; padding:12px 20px; font:700 18px/1 var(--body); color:var(--ink);
         background:var(--yellow); border:3px solid var(--ink); border-radius:12px; box-shadow:4px 4px 0 var(--ink); cursor:pointer; }
  .btn:active { transform:translate(2px,2px); box-shadow:2px 2px 0 var(--ink); }
  .btn:disabled { opacity:.6; cursor:wait; }
  .btn:focus-visible { outline:4px solid var(--blue); outline-offset:3px; }
  .err { color:#c00; font-weight:700; margin-top:10px; }
  .fine { font-size:15px; color:#333; margin:10px 0 0; }
  details.adv { margin-top:12px; font-size:15px; } details.adv summary { cursor:pointer; font-weight:700; }
  .linkbox { display:flex; gap:8px; }
  .linkbox input { font:14px ui-monospace, Menlo, monospace; }
  .linkbox .btn { margin:0; white-space:nowrap; }
  .waiting { font-weight:700; color:#555; }
  ul.how { margin:0; padding-left:22px; } ul.how li { margin:7px 0; }
  ul.how b { background:var(--yellow); padding:0 3px; }
  code { font:15px ui-monospace, Menlo, monospace; background:#f0f0f0; padding:1px 5px; border-radius:5px; }
  .say { display:inline-block; margin-top:8px; font:400 22px/1.2 var(--display); background:var(--blue); color:var(--paper);
         padding:8px 14px; border-radius:14px; border:3px solid var(--ink); transform:rotate(-1.5deg); }
  .warn { margin-top:34px; border:3px dashed var(--ink); border-radius:14px; padding:14px 16px; font-size:15px; background:#fff7cc; }
  details.prompt { margin-top:22px; font-size:15px; } details.prompt summary { cursor:pointer; font-weight:700; }
  pre { white-space:pre-wrap; font:12.5px/1.45 ui-monospace, Menlo, monospace; background:#f4f4f4; padding:12px;
        border-radius:10px; border:2px solid var(--ink); max-height:340px; overflow:auto; }
  footer { margin-top:28px; font-size:15px; } footer a { color:var(--ink); font-weight:700; }
  .hidden { display:none !important; }
  @media (max-width:420px) { .duo { gap:10px; } button.bubble { font-size:16px; padding:12px; } }
</style>
</head>
<body>
<header class="hero {{HERO_CLASS}}">
  <div class="top">
  <div class="tag">voice flashcards, but rude</div>
  <h1 class="name" aria-label="Linglong"><span>L</span><span>i</span><span>n</span><span>g</span><span>l</span><span>o</span><span>n</span><span>g</span></h1>
  </div>
  <div class="duo">
    {{PORTRAIT}}
    <button class="bubble" id="bubble" type="button" aria-live="polite">
      <span id="quote">Work ends at a 5. It is 4:58. We review fast.</span>
      <small>tap for more wisdom</small>
    </button>
  </div>
  <a class="down" href="#setup">Sign up
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v15m0 0-6-6m6 6 6-6" stroke="currentColor" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
  </a>
</header>

<main class="setup" id="setup">
  <div class="wrap">
    <h2>Set up in 3 minutes</h2>
    <p class="lede">Say your Anki answers out loud. He grades you, rates the card, and your phone app stays in sync. Works with ChatGPT or Claude: pick yours and the steps change to match.</p>

    <div class="toggle" role="radiogroup" aria-label="Which assistant do you use?">
      <input type="radio" name="app" id="pick-chatgpt" value="chatgpt" checked><label for="pick-chatgpt">ChatGPT</label>
      <input type="radio" name="app" id="pick-claude" value="claude"><label for="pick-claude">Claude</label>
    </div>

    <ol class="steps">
      <li>
        <h3>Connect your Anki account</h3>
        <form id="f" class="card">
          <label class="f" for="u">AnkiWeb email</label>
          <input class="t" id="u" type="email" autocomplete="username" required>
          <label class="f" for="p">AnkiWeb password</label>
          <input class="t" id="p" type="password" autocomplete="current-password" required>
          <details class="adv"><summary>I run my own sync server</summary>
            <label class="f" for="e">Sync server URL</label>
            <input class="t" id="e" type="url" placeholder="https://your-sync-server.example/">
          </details>
          <button class="btn" id="go" type="submit">Get my link</button>
          <div id="err" class="err" role="alert"></div>
        </form>
        <p class="fine">Your password is used once and never stored. Your link holds an encrypted key instead, so keep it private like a password.</p>
      </li>

      <li>
        <h3>Copy your link</h3>
        <p id="none" class="waiting">Your link shows up here after step 1.</p>
        <div id="out" class="linkbox hidden">
          <input class="t" id="link" readonly aria-label="Your personal link">
          <button class="btn" id="copy" type="button">Copy</button>
        </div>
      </li>

      <li>
        <h3 class="only-chatgpt">Add Linglong to ChatGPT</h3>
        <h3 class="only-claude">Add Linglong to Claude</h3>
        <div class="card only-chatgpt">
          <ul class="how">
            <li>Do this once, on a computer, at <b>chatgpt.com</b>. You need a paid plan (Plus or higher).</li>
            <li>Click your name in the bottom-left corner, then <b>Settings</b>.</li>
            <li>Turn on <b>Developer mode</b>. It's under <b>Security and login</b>. In older layouts it's under <b>Apps</b> or <b>Connectors</b>, then <b>Advanced settings</b>.</li>
            <li>Open <b>Plugins</b> (sometimes called Apps or Connectors), click <b>Add</b>, then <b>Create MCP app</b>.</li>
            <li>Name: <code>Linglong</code>. URL: paste your link. Authentication: <b>No authentication</b>. Tick the box saying you trust it, then click <b>Create</b>.</li>
          </ul>
        </div>
        <div class="card only-claude">
          <ul class="how">
            <li>Do this once, on a computer. Works on the free plan, which allows one custom connector.</li>
            <li>Go to <b>claude.ai/customize/connectors</b>.</li>
            <li>Click <b>+</b>, then <b>Add custom connector</b>.</li>
            <li>Name: <code>Linglong</code>. URL: paste your link. Choose <b>No sign-in</b>, then <b>Add</b>.</li>
            <li>It appears in the Claude phone app automatically; there's nothing to set up there.</li>
          </ul>
        </div>
      </li>

      <li>
        <h3>Talk to him</h3>
        <div class="card only-chatgpt">
          <ul class="how">
            <li>Open the <b>ChatGPT</b> app on your phone and start a new chat.</li>
            <li>Tap <b>+</b> and turn on <b>Linglong</b>.</li>
            <li>Tap the voice button and say:</li>
          </ul>
          <span class="say">"Quiz me on Spanish."</span>
          <p class="fine">He reads the question, waits, checks your answer, suggests a rating, and saves it once you agree. If ChatGPT asks you to approve a rating, tap approve.</p>
        </div>
        <div class="card only-claude">
          <ul class="how">
            <li>Open the <b>Claude</b> app on your phone and start a new chat.</li>
            <li>Tap the <b>tools</b> button and make sure <b>Linglong</b> is on.</li>
            <li>Tap the voice button and say:</li>
          </ul>
          <span class="say">"Quiz me on Spanish."</span>
          <p class="fine">The first time Claude asks to use Linglong's tools, choose <b>Always allow</b> so it doesn't stop you on every card. If voice mode won't use connectors, type or dictate in a normal chat instead.</p>
        </div>
      </li>
    </ol>

    <p class="warn"><b>Unofficial.</b> AnkiWeb's terms don't allow third-party apps, so AnkiWeb could turn off syncing for your account. Your cards stay on your phone and computer either way. Linglong never uploads over your collection.</p>

    <details class="prompt"><summary>He's not acting like Linglong?</summary>
      <p class="only-chatgpt">The rules load automatically, but if ChatGPT ignores them, create a ChatGPT <b>Project</b>, paste the text below into its instructions, and start your voice chats inside that project.</p>
      <p class="only-claude">Claude may not load the rules automatically. Create a Claude <b>Project</b>, paste the text below into its instructions, and start your chats inside that project.</p>
      <pre>{{PROMPT}}</pre>
    </details>
    <footer>Open source: <a href="https://github.com/hudsonmp/anki-voice">github.com/hudsonmp/anki-voice</a></footer>
  </div>
</main>

<script>
const $ = (id) => document.getElementById(id);

// quotes: tap the bubble
const quotes = [
  "Work ends at a 5. It is 4:58. We review fast.",
  "Flashcard you don't say out loud is not a real flashcard.",
  "I take a many naps. You take a many reviews.",
  "Wrong answer smells like a durian. But you will learn.",
  "In China, flashcards come by drone in five minutes. Here you have to talk.",
  "I could write a 10 back doors into your deck. I won't. Study.",
  "Stop a being so weak. It is only twenty cards.",
];
let qi = 0;
$("bubble").addEventListener("click", () => { qi = (qi + 1) % quotes.length; $("quote").textContent = quotes[qi]; });

// ChatGPT / Claude toggle, remembered in the URL (#claude)
function setApp(app) {
  document.body.classList.toggle("claude", app === "claude");
  $("pick-" + app).checked = true;
}
document.querySelectorAll('input[name="app"]').forEach((r) =>
  r.addEventListener("change", () => { setApp(r.value); history.replaceState(null, "", r.value === "claude" ? "#claude" : "#chatgpt"); }));
if (location.hash === "#claude") setApp("claude");

// connect
$("f").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("err").textContent = ""; $("go").disabled = true; $("go").textContent = "Connecting…";
  try {
    const r = await fetch("/api/connect", { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ username: $("u").value, password: $("p").value, endpoint: $("e").value || null }) });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "Couldn't connect. Check your AnkiWeb email and password.");
    $("link").value = j.mcp_url; $("none").classList.add("hidden"); $("out").classList.remove("hidden");
    $("p").value = "";
    $("out").scrollIntoView({ behavior: "smooth", block: "center" });
  } catch (e) { $("err").textContent = e.message; }
  finally { $("go").disabled = false; $("go").textContent = "Get my link"; }
});
$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText($("link").value);
  $("copy").textContent = "Copied";
  setTimeout(() => ($("copy").textContent = "Copy"), 1500);
});
</script>
</body>
</html>
"""
