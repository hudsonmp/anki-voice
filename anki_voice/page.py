"""Setup page, in the style of a 1999 personal homepage. Kept in Python so serverless
bundling always includes it.

Placeholders filled by main.py:
  {{PROMPT}}        escaped review instructions (fallback copy)
  {{HERO_BG}}       CSS url(...) of the hero photo, or "none"
  {{HERO_CLASS}}    "photo" when a hero photo is set
  {{PORTRAIT}}      Ling Long's picture, or a broken-image joke
"""

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>~*~ LINGLONG'S HOMEPAGE ~*~ talk to your flashcards</title>
<meta name="description" content="Review your Anki cards out loud with ChatGPT or Claude. Linglong grades you. He is not nice.">
<style>
  :root {
    --rainbow: linear-gradient(90deg, #ff0000, #ff8000, #ffff00, #00ff00, #00ffff, #0000ff, #8000ff, #ff00ff,
               #ff0000, #ff8000, #ffff00, #00ff00, #00ffff, #0000ff, #8000ff, #ff00ff, #ff0000);
    --serif: "Times New Roman", Times, serif;
    --comic: "Comic Sans MS", "Chalkboard SE", "Comic Neue", cursive;
    --win: #c0c0c0;
  }
  * { box-sizing:border-box; }
  html { scroll-behavior:smooth; }
  body { margin:0; font:17px/1.45 var(--serif); color:#000; background:#000; }
  a { color:#0000ee; } a:visited { color:#551a8b; }

  /* letters get wrapped in spans by the script at the bottom */
  .rb span:nth-child(7n+1){color:#ff0000} .rb span:nth-child(7n+2){color:#ff8c00}
  .rb span:nth-child(7n+3){color:#ffff00} .rb span:nth-child(7n+4){color:#00ff00}
  .rb span:nth-child(7n+5){color:#00ffff} .rb span:nth-child(7n+6){color:#4d6bff}
  .rb span:nth-child(7n+7){color:#ff40ff}
  .outline { text-shadow:-2px -2px 0 #000, 2px -2px 0 #000, -2px 2px 0 #000, 2px 2px 0 #000,
                         0 -2px 0 #000, 0 2px 0 #000, -2px 0 0 #000, 2px 0 0 #000, 3px 4px 0 #000; }

  /* ---------- IE info bar ---------- */
  .infobar { display:flex; gap:6px; align-items:center; background:#ffffe1; border-bottom:1px solid #a0a0a0;
             font:13px/1.3 Tahoma, Verdana, sans-serif; padding:5px 8px; color:#000; text-decoration:none; }
  .infobar:hover { background:#316ac5; color:#fff; }

  /* ---------- hero: one full screen ---------- */
  .hero { height:100vh; height:100svh; min-height:600px; display:flex; flex-direction:column; background:var(--rainbow); }
  .band { text-align:center; padding:10px 12px 8px; }
  .wordart {
    margin:2px 0 4px; font:900 clamp(46px, 14.5vw, 150px)/0.95 var(--serif); letter-spacing:0.02em;
    transform:perspective(500px) rotateX(14deg); display:inline-block;
    text-shadow: 1px 1px 0 #600, 2px 2px 0 #700, 3px 3px 0 #800, 4px 4px 0 #900, 5px 5px 0 #a00,
                 6px 6px 0 #b00, 7px 7px 0 #000, 9px 11px 6px rgba(0,0,0,.45);
    -webkit-text-stroke:1.5px #000;
  }
  .behold { margin:0; font:700 15px/1.3 var(--serif); color:#000; }
  .verse { margin:8px auto 0; max-width:720px; font:700 clamp(19px, 5.3vw, 34px)/1.15 var(--serif); }
  .cite { display:block; margin-top:4px; font:700 15px var(--serif); color:#fff; text-shadow:1px 1px 0 #000, -1px -1px 0 #000, 1px -1px 0 #000, -1px 1px 0 #000; }
  .photo-area { flex:1 1 auto; position:relative; display:flex; flex-direction:column; justify-content:flex-end;
                align-items:center; padding:0 10px max(16px, env(safe-area-inset-bottom)); min-height:0; }
  .hero.photo .photo-area { background:{{HERO_BG}} center top / auto 100% no-repeat; }
  .row { display:flex; align-items:center; justify-content:center; gap:12px; flex-wrap:wrap; }

  /* beveled 3D button, 1998 style */
  .bevel { display:inline-block; background:#7fd; border:5px outset #b8ffe8; color:#000; text-decoration:none;
           font:900 clamp(17px, 4.6vw, 24px)/1.05 var(--serif); padding:12px 14px; text-align:center;
           box-shadow:0 0 0 3px #000, 5px 6px 0 3px rgba(0,0,0,.5); }
  .bevel:active { border-style:inset; }
  .bevel:focus-visible, .diamond:focus-visible, .gift:focus-visible { outline:3px dashed #fff; outline-offset:5px; }
  .enter { background:#55e3a0; border-color:#a6ffd2; font-size:clamp(20px, 5.4vw, 28px); }
  .diamond { all:unset; cursor:pointer; width:78px; height:78px; display:grid; place-items:center; }
  .diamond span { width:56px; height:56px; transform:rotate(45deg); background:#e00; border:3px solid #fff;
                  box-shadow:0 0 0 2px #000; display:grid; place-items:center; }
  .diamond b { transform:rotate(-45deg); color:#fff; font:900 13px/1 var(--serif); text-align:center; }
  .seal { width:74px; height:74px; border-radius:50%; background:radial-gradient(#fff 55%, #bbb); border:3px solid #000;
          display:grid; place-items:center; text-align:center; font:700 11px/1.05 var(--serif); color:#000;
          text-decoration:none; transform:rotate(-8deg); padding:6px; }
  .tile { font-size:34px; display:inline-block; animation:spin 2.4s linear infinite; filter:drop-shadow(2px 2px 0 #000); }
  @keyframes spin { to { transform:rotateY(360deg); } }

  /* ---------- below the fold: tiled photo, like it's 1999 ---------- */
  .tiled { background:#222 {{HERO_BG}} 0 0 / 150px auto repeat; padding:0 0 40px; }
  .marquee { overflow:hidden; white-space:nowrap; background:#000; color:#ff0; font:700 16px/30px var(--comic);
             border-top:3px ridge #ff0; border-bottom:3px ridge #ff0; }
  .marquee > span { display:inline-block; padding-left:100%; animation:scroll 22s linear infinite; }
  @keyframes scroll { to { transform:translateX(-100%); } }
  nav.links { background:var(--rainbow); text-align:center; padding:8px 6px; font:700 15px/1.9 var(--serif); }
  nav.links a { margin:0 5px; }
  .construction { height:14px; background:repeating-linear-gradient(-45deg, #000 0 14px, #ffd000 14px 28px); }

  .win { max-width:640px; margin:26px auto 0; background:var(--win); border:2px outset #fff;
         box-shadow:1px 1px 0 #000, 4px 4px 0 rgba(0,0,0,.4); font:15px/1.45 Tahoma, Verdana, "Segoe UI", sans-serif; }
  .titlebar { display:flex; align-items:center; justify-content:space-between; gap:8px; padding:3px 4px 3px 8px;
              background:linear-gradient(90deg, #000080, #1084d0); color:#fff; font:700 14px Tahoma, Verdana, sans-serif; }
  .titlebar .btns { display:flex; gap:2px; }
  .titlebar .btns i { width:20px; height:18px; background:var(--win); border:2px outset #fff; color:#000; font:700 11px/14px Tahoma, sans-serif;
                      text-align:center; font-style:normal; }
  .winbody { padding:14px 16px 16px; }
  .winbody h2 { margin:0 0 10px; font:900 26px/1.1 var(--serif); }
  .winbody h3 { margin:0 0 8px; font:700 18px Tahoma, Verdana, sans-serif; }
  .winbody p { margin:0 0 10px; }
  .wrap-pad { padding:0 10px; }

  .toggle { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin:6px 0 2px; }
  .toggle input { position:absolute; opacity:0; pointer-events:none; }
  .toggle label { background:var(--win); border:3px outset #fff; padding:10px; text-align:center; cursor:pointer;
                  font:700 18px Tahoma, Verdana, sans-serif; }
  .toggle input:checked + label { border-style:inset; background:#fff; }
  #pick-chatgpt:checked + label { color:#007a3d; } #pick-claude:checked + label { color:#c15000; }
  .toggle input:focus-visible + label { outline:2px dotted #000; outline-offset:-7px; }
  body:not(.claude) .only-claude, body.claude .only-chatgpt { display:none; }

  label.f { display:block; font-weight:700; margin:10px 0 3px; }
  input.t { width:100%; padding:8px; font:16px Tahoma, Verdana, sans-serif; background:#fff; border:2px inset #fff;
            box-shadow:inset 1px 1px 0 #808080; color:#000; }
  input.t:focus { outline:2px dotted #000; outline-offset:2px; }
  .btn { margin-top:12px; padding:8px 22px; background:var(--win); border:3px outset #fff; font:700 16px Tahoma, Verdana, sans-serif;
         color:#000; cursor:pointer; box-shadow:1px 1px 0 #000; }
  .btn:active { border-style:inset; }
  .btn:disabled { color:#808080; cursor:wait; }
  .btn:focus-visible { outline:2px dotted #000; outline-offset:-6px; }
  .err { color:#c00; font-weight:700; margin-top:8px; }
  .fine { font-size:14px; }
  .linkbox { display:flex; gap:8px; } .linkbox input { font:13px ui-monospace, Menlo, monospace; } .linkbox .btn { margin:0; }
  ol.how { margin:0; padding-left:24px; } ol.how li { margin:6px 0; }
  ol.how b { background:#ffff80; padding:0 2px; }
  code { font:14px ui-monospace, Menlo, monospace; background:#fff; border:1px solid #808080; padding:0 4px; }
  .say { display:inline-block; margin:6px 0 4px; font:900 24px/1.1 var(--serif); }
  details summary { cursor:pointer; font-weight:700; }
  pre { white-space:pre-wrap; font:12px/1.45 ui-monospace, Menlo, monospace; background:#fff; border:2px inset #fff;
        padding:10px; max-height:320px; overflow:auto; }
  .about { display:flex; gap:14px; align-items:flex-start; }
  .portrait { flex:0 0 auto; width:120px; border:3px ridge #fff; background:#fff; }
  .portrait img { display:block; width:100%; aspect-ratio:4/5; object-fit:cover; }
  .portrait .broken { aspect-ratio:4/5; display:flex; flex-direction:column; gap:4px; align-items:flex-start; padding:6px;
                      font:11px/1.2 Tahoma, sans-serif; color:#000; border:1px solid #808080; }
  .gift { margin-top:4px; }

  footer { text-align:center; padding:26px 10px 0; color:#fff; font:700 14px var(--serif); text-shadow:1px 1px 0 #000; }
  .badges { display:flex; flex-wrap:wrap; justify-content:center; gap:8px; margin-bottom:14px; }
  .badge { width:88px; height:31px; display:grid; place-items:center; text-align:center; font:700 9px/1.05 Verdana, sans-serif;
           border:2px outset #fff; color:#000; text-shadow:none; text-decoration:none; }
  .counter { display:inline-flex; gap:2px; margin:4px 0 10px; }
  .counter i { font:700 20px/28px "Courier New", monospace; font-style:normal; width:20px; background:#000; color:#0f0;
               border:1px solid #444; text-shadow:none; }
  dialog { padding:0; border:0; background:transparent; max-width:min(92vw, 380px); }
  dialog::backdrop { background:rgba(0,0,0,.35); }
  dialog .win { margin:0; }
  .hidden { display:none !important; }

  @media (prefers-reduced-motion: reduce) {
    .marquee > span, .tile { animation:none; } .marquee > span { padding-left:10px; } html { scroll-behavior:auto; }
  }
  @media (max-width:420px) { .about { flex-direction:column; align-items:center; } .portrait { width:150px; } }
</style>
</head>
<body>
<header class="hero {{HERO_CLASS}}">
  <a class="infobar" href="#setup">&#9888;&#65039; Your flashcards are possibly not reviewed. Trust in Linglong solely for the remembering of all your cards. Click here.</a>
  <div class="band">
    <p class="behold">Behold, now is the review time; behold, it is a 4:58. &ndash;&nbsp;Linglong&nbsp;4:58</p>
    <h1 class="wordart rb" aria-label="Linglong">LINGLONG</h1>
    <p class="verse rb outline">For the wages of skipping reviews is forgetting; but the gift of Linglong is eternal recall through spaced repetition.</p>
    <span class="cite">&ndash;Linglong 5:00 (The Holy Anki)</span>
  </div>
  <div class="photo-area">
    <div class="row">
      <button class="diamond" type="button" data-gift aria-label="Free gift: a word from Linglong"><span><b>FREE<br>GIFT</b></span></button>
      <a class="bevel enter" href="#setup">CLICK HERE<br>TO ENTER</a>
      <a class="seal" href="#about">Visit our DURIAN page</a>
    </div>
  </div>
</header>

<div class="tiled">
  <div class="marquee" aria-hidden="true"><span>&#9733; WELCOME TO LINGLONG'S HOMEPAGE &#9733; YOU ARE VISITOR #000420 &#9733; WORK ENDS AT A 5 &#9733; SAY YOUR ANSWERS OUT LOUD &#9733; NOW WITH CHATGPT AND CLAUDE &#9733; DURIAN SMELLS LIKE A SHIT BUT TASTES AMAZING &#9733;</span></div>
  <nav class="links"><a href="#setup">SIGN UP</a> | <a href="#setup" data-app="chatgpt">CHATGPT</a> | <a href="#setup" data-app="claude">CLAUDE</a> | <a href="#about">ABOUT LINGLONG</a> | <a href="#" data-gift>FREE GIFT</a> | <a href="https://github.com/hudsonmp/anki-voice">SOURCE CODE</a></nav>
  <div class="construction" aria-hidden="true"></div>

  <main class="wrap-pad" id="setup">
    <section class="win">
      <div class="titlebar"><span>Sign up for Linglong - Microsoft Internet Explorer</span><span class="btns" aria-hidden="true"><i>_</i><i>&#9633;</i><i>&times;</i></span></div>
      <div class="winbody">
        <h2 class="rb outline">Set up in 3 minutes</h2>
        <p>Say your Anki answers out loud. He grades you, rates the card, and your phone app stays in sync. Which one do you use?</p>
        <div class="toggle" role="radiogroup" aria-label="Which assistant do you use?">
          <input type="radio" name="app" id="pick-chatgpt" value="chatgpt" checked><label for="pick-chatgpt">ChatGPT</label>
          <input type="radio" name="app" id="pick-claude" value="claude"><label for="pick-claude">Claude</label>
        </div>
      </div>
    </section>

    <section class="win">
      <div class="titlebar"><span>Step 1 of 4: Connect your Anki account</span><span class="btns" aria-hidden="true"><i>_</i><i>&#9633;</i><i>&times;</i></span></div>
      <div class="winbody">
        <form id="f">
          <label class="f" for="u">AnkiWeb email</label>
          <input class="t" id="u" type="email" autocomplete="username" required>
          <label class="f" for="p">AnkiWeb password</label>
          <input class="t" id="p" type="password" autocomplete="current-password" required>
          <details style="margin-top:10px"><summary>I run my own sync server</summary>
            <label class="f" for="e">Sync server URL</label>
            <input class="t" id="e" type="url" placeholder="https://your-sync-server.example/">
          </details>
          <button class="btn" id="go" type="submit">Get my link</button>
          <div id="err" class="err" role="alert"></div>
        </form>
        <p class="fine" style="margin-top:10px">Your password is used once and never stored. Your link holds an encrypted key instead, so keep it private like a password.</p>
      </div>
    </section>

    <section class="win">
      <div class="titlebar"><span>Step 2 of 4: Copy your link</span><span class="btns" aria-hidden="true"><i>_</i><i>&#9633;</i><i>&times;</i></span></div>
      <div class="winbody">
        <p id="none">Your link shows up here after step 1.</p>
        <div id="out" class="linkbox hidden">
          <input class="t" id="link" readonly aria-label="Your personal link">
          <button class="btn" id="copy" type="button">Copy</button>
        </div>
      </div>
    </section>

    <section class="win">
      <div class="titlebar"><span class="only-chatgpt">Step 3 of 4: Add Linglong to ChatGPT</span><span class="only-claude">Step 3 of 4: Add Linglong to Claude</span><span class="btns" aria-hidden="true"><i>_</i><i>&#9633;</i><i>&times;</i></span></div>
      <div class="winbody">
        <ol class="how only-chatgpt">
          <li>Do this once, on a computer, at <b>chatgpt.com</b>. You need a paid plan (Plus or higher).</li>
          <li>Click your name in the bottom-left corner, then <b>Settings</b>.</li>
          <li>Turn on <b>Developer mode</b>. It's under <b>Security and login</b>. In older layouts it's under <b>Apps</b> or <b>Connectors</b>, then <b>Advanced settings</b>.</li>
          <li>Open <b>Plugins</b> (sometimes called Apps or Connectors), click <b>Add</b>, then <b>Create MCP app</b>.</li>
          <li>Name: <code>Linglong</code>. URL: paste your link. Authentication: <b>No authentication</b>. Tick the box saying you trust it, then click <b>Create</b>.</li>
        </ol>
        <ol class="how only-claude">
          <li>Do this once, on a computer. Works on the free plan, which allows one custom connector.</li>
          <li>Go to <b>claude.ai/customize/connectors</b>.</li>
          <li>Click <b>+</b>, then <b>Add custom connector</b>.</li>
          <li>Name: <code>Linglong</code>. URL: paste your link. Choose <b>No sign-in</b>, then <b>Add</b>.</li>
          <li>It appears in the Claude phone app automatically; there's nothing to set up there.</li>
        </ol>
      </div>
    </section>

    <section class="win">
      <div class="titlebar"><span>Step 4 of 4: Talk to him</span><span class="btns" aria-hidden="true"><i>_</i><i>&#9633;</i><i>&times;</i></span></div>
      <div class="winbody">
        <ol class="how only-chatgpt">
          <li>Open the <b>ChatGPT</b> app on your phone and start a new chat.</li>
          <li>Tap <b>+</b> and turn on <b>Linglong</b>.</li>
          <li>Tap the voice button and say:</li>
        </ol>
        <ol class="how only-claude">
          <li>Open the <b>Claude</b> app on your phone and start a new chat.</li>
          <li>Tap the <b>tools</b> button and make sure <b>Linglong</b> is on.</li>
          <li>Tap the voice button and say:</li>
        </ol>
        <p class="say rb outline">"Quiz me on Spanish."</p>
        <p class="fine only-chatgpt">He reads the question, waits, checks your answer, suggests a rating, and saves it once you agree. If ChatGPT asks you to approve a rating, tap approve.</p>
        <p class="fine only-claude">The first time Claude asks to use Linglong's tools, choose <b>Always allow</b> so it doesn't stop you on every card. If voice mode won't use connectors, type or dictate in a normal chat instead.</p>
        <details><summary>He's not acting like Linglong?</summary>
          <p class="only-chatgpt" style="margin-top:8px">The rules load automatically, but if ChatGPT ignores them, create a ChatGPT <b>Project</b>, paste the text below into its instructions, and start your voice chats inside that project.</p>
          <p class="only-claude" style="margin-top:8px">Claude may not load the rules automatically. Create a Claude <b>Project</b>, paste the text below into its instructions, and start your chats inside that project.</p>
          <pre>{{PROMPT}}</pre>
        </details>
      </div>
    </section>

    <section class="win" id="about">
      <div class="titlebar"><span>About Linglong.txt - Notepad</span><span class="btns" aria-hidden="true"><i>_</i><i>&#9633;</i><i>&times;</i></span></div>
      <div class="winbody about">
        {{PORTRAIT}}
        <div>
          <p>Ex-DeepSeek systems engineer. Takes a many naps. Eats durian for health. Plays mahjong with his uncle at a 5:00 sharp.</p>
          <p><b>Words of wisdom:</b> <span id="quote">Flashcard you don't say out loud is not a real flashcard.</span></p>
          <button class="btn gift" type="button" data-gift>More wisdom</button>
        </div>
      </div>
    </section>

    <section class="win">
      <div class="titlebar"><span>Warning</span><span class="btns" aria-hidden="true"><i>&times;</i></span></div>
      <div class="winbody"><p style="margin:0">&#9888;&#65039; <b>Unofficial.</b> AnkiWeb's terms don't allow third-party apps, so AnkiWeb could turn off syncing for your account. Your cards stay on your phone and computer either way. Linglong never uploads over your collection.</p></div>
    </section>
  </main>

  <footer>
    <div class="badges">
      <span class="badge" style="background:#10a37f;color:#fff">Best viewed with ChatGPT</span>
      <span class="badge" style="background:#f2a07b">Claude<br>NOW!</span>
      <span class="badge" style="background:#ffd000">Made with<br>Notepad</span>
      <a class="badge" style="background:#ccc" href="https://github.com/hudsonmp/anki-voice">Open source!<br>View source</a>
    </div>
    You are visitor number<br>
    <span class="counter" aria-label="000420"><i>0</i><i>0</i><i>0</i><i>4</i><i>2</i><i>0</i></span><br>
    <span class="tile" aria-hidden="true">&#x1F004;</span> Work ends at a 5. <span class="tile" aria-hidden="true">&#x1F004;</span>
  </footer>
</div>

<dialog id="giftbox">
  <div class="win">
    <div class="titlebar"><span>Message from Linglong</span><span class="btns" aria-hidden="true"><i>&times;</i></span></div>
    <div class="winbody">
      <p id="giftquote"></p>
      <form method="dialog" style="text-align:center"><button class="btn" style="margin:0">OK</button></form>
    </div>
  </div>
</dialog>

<script>
const $ = (id) => document.getElementById(id);

// rainbow letters: wrap each letter of .rb elements in a span
document.querySelectorAll(".rb").forEach((el) => {
  const text = el.textContent; el.textContent = "";
  for (const ch of text) { const s = document.createElement("span"); s.textContent = ch; el.appendChild(s); }
});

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
document.querySelectorAll("[data-gift]").forEach((b) => b.addEventListener("click", (ev) => {
  ev.preventDefault(); qi = (qi + 1) % quotes.length;
  $("quote").textContent = quotes[qi]; $("giftquote").textContent = quotes[qi];
  if (!b.classList.contains("gift")) $("giftbox").showModal();
}));

// ChatGPT / Claude toggle, remembered in the URL (#claude)
function setApp(app) { document.body.classList.toggle("claude", app === "claude"); $("pick-" + app).checked = true; }
document.querySelectorAll('input[name="app"]').forEach((r) =>
  r.addEventListener("change", () => { setApp(r.value); history.replaceState(null, "", "#" + r.value); }));
document.querySelectorAll("[data-app]").forEach((a) => a.addEventListener("click", () => setApp(a.dataset.app)));
if (location.hash === "#claude") setApp("claude");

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
  $("copy").textContent = "Copied"; setTimeout(() => ($("copy").textContent = "Copy"), 1500);
});
</script>
</body>
</html>
"""
