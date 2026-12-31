"""
OpenNIC Search static site generator — CupX Corporation branding.

Generates:
- public/index.html: Google-style CupX search homepage (always-visible search box, ?q= support)
- public/search/index.html: Redirect shim so /search?q=<query> works seamlessly
- public/pages/*.html: Individual domain detail pages (links open in same 2nd tab)
- public/favicon.png: Copied from repo-root favicon.png (if present)
- public/favicon.svg: Lightweight SVG fallback favicon

Pagefind indexing is performed separately by GitHub Actions.
"""

import html
import json
import os
import re
import shutil
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.join(HERE, "..")
DATA_DIR = os.path.join(ROOT_DIR, "data")
PAGES_DIR = os.path.join(DATA_DIR, "pages")
PUBLIC_DIR = os.path.join(ROOT_DIR, "public")
PUBLIC_PAGES_DIR = os.path.join(PUBLIC_DIR, "pages")
PUBLIC_SEARCH_DIR = os.path.join(PUBLIC_DIR, "search")
ROOT_FAVICON_PNG = os.path.join(ROOT_DIR, "favicon.png")


# ---------------------------------------------------------
# SHARED COMPACT CUPX FOOTER (~50% height)
# ---------------------------------------------------------

CUPX_FOOTER_TEMPLATE = """<footer>
    <div class="footer-wrap">
        <div class="footer-row">
            <div class="footer-left">
                <a class="footer-brand-link" href="https://cupx.in/" target="_blank" rel="noopener noreferrer">
                    <img src="https://cupx.in/favicon.svg" alt="CupX logo">
                    <span>CupX</span>
                </a>
                <span class="footer-sep" aria-hidden="true">·</span>
                <span class="footer-copy">© <span id="year">__YEAR__</span> CupX Corporation</span>
            </div>
            <div class="footer-links">
                <a href="https://cupx.in/#products" target="_blank" rel="noopener noreferrer">Products</a>
                <a href="https://cupx.in/about" target="_blank" rel="noopener noreferrer">About</a>
                <a href="https://cupx.in/contact" target="_blank" rel="noopener noreferrer">Contact</a>
                <a href="https://tools.cupx.in" target="_blank" rel="noopener noreferrer">Tools</a>
                <a href="https://library.cupx.in" target="_blank" rel="noopener noreferrer">Library</a>
                <a href="https://auth.cupx.in" target="_blank" rel="noopener noreferrer">Account</a>
                <a href="https://cupx.in/privacy" target="_blank" rel="noopener noreferrer">Privacy</a>
                <a href="https://cupx.in/terms" target="_blank" rel="noopener noreferrer">Terms</a>
                <a class="footer-handle" href="https://github.com/erfaisal" target="_blank" rel="noopener noreferrer">@erfaisal</a>
            </div>
        </div>
    </div>
</footer>"""


# ---------------------------------------------------------
# /search?q=... STATIC REDIRECT PAGE
# ---------------------------------------------------------

SEARCH_REDIRECT_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#f8f8f5">
<title>Searching OpenNIC — CupX</title>
<link rel="icon" type="image/png" href="../favicon.png">
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<script>
(function () {
    var target = "../" + (window.location.search || "") + (window.location.hash || "");
    window.location.replace(target);
})();
</script>
<style>
body {
    margin: 0;
    min-height: 100vh;
    display: grid;
    place-items: center;
    background: #f8f8f5;
    color: #11120f;
    font-family: "DM Sans", system-ui, -apple-system, sans-serif;
    font-size: 14px;
}
a { color: #258e2a; font-weight: 700; }
</style>
</head>
<body data-pagefind-ignore>
<p>Redirecting to <a id="fallback" href="../">OpenNIC Search</a>…</p>
<script>
(function () {
    var a = document.getElementById("fallback");
    if (a) a.href = "../" + (window.location.search || "") + (window.location.hash || "");
})();
</script>
</body>
</html>
"""


# ---------------------------------------------------------
# INDIVIDUAL DOMAIN PAGE (opens target site in SAME 2nd tab)
# ---------------------------------------------------------

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f8f8f5">
<title>__TITLE__ | OpenNIC Search — CupX</title>
<meta data-pagefind-filter="tld[content]" content="__TLD__">
<meta name="robots" content="noindex">
<link rel="icon" type="image/png" href="../favicon.png">
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">

<style>
:root {
    --ink: #11120f;
    --muted: #696b65;
    --paper: #f8f8f5;
    --white: #ffffff;
    --line: #e8e9e3;
    --green: #42d045;
    --green-deep: #258e2a;
    --blue: #76d0fa;
    --peach: #fbc494;
    --yellow: #fdfa4a;
    --shadow: 0 16px 44px rgba(25, 29, 20, 0.06);
    --width: 1120px;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }

body {
    margin: 0;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    background: var(--paper);
    color: var(--ink);
    font-family: "DM Sans", Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 15px;
    line-height: 1.65;
    -webkit-font-smoothing: antialiased;
}

a { color: inherit; text-decoration: none; }

.topline {
    height: 4px;
    background: linear-gradient(90deg, var(--green) 0 25%, var(--blue) 25% 50%, var(--peach) 50% 75%, var(--yellow) 75%);
}

.site-header {
    height: 68px;
    padding: 0 max(20px, calc((100vw - var(--width)) / 2));
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    border-bottom: 1px solid var(--line);
    background: rgba(248, 248, 245, 0.92);
    backdrop-filter: blur(8px);
    position: sticky;
    top: 0;
    z-index: 10;
}

.brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
}

.brand-mark {
    width: 36px;
    height: 36px;
    object-fit: contain;
    border-radius: 10px;
    mix-blend-mode: multiply;
    flex: none;
}

.brand-copy {
    display: flex;
    flex-direction: column;
    line-height: 1.15;
    min-width: 0;
}

.brand-copy strong {
    font-size: 16px;
    font-weight: 800;
    letter-spacing: -0.5px;
    white-space: nowrap;
}

.brand-copy small {
    margin-top: 2px;
    font-size: 9px;
    font-weight: 700;
    letter-spacing: 1.25px;
    text-transform: uppercase;
    color: var(--muted);
    white-space: nowrap;
}

.back-link {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 8px 14px;
    border: 1px solid var(--line);
    border-radius: 999px;
    background: var(--white);
    color: #3d4039;
    font-size: 13px;
    font-weight: 700;
    white-space: nowrap;
    transition: border-color 0.2s, transform 0.2s;
}

.back-link:hover {
    border-color: var(--ink);
    transform: translateY(-1px);
}

main {
    width: min(860px, calc(100% - 40px));
    margin: 0 auto;
    padding: clamp(32px, 5.5vw, 56px) 0 64px;
    flex: 1;
}

.eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    border: 1px solid #dde7d9;
    border-radius: 999px;
    background: #eff7ec;
    color: #2f5e33;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.1px;
    text-transform: uppercase;
}

.eyebrow i {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--green);
    box-shadow: 0 0 0 3px rgba(66, 208, 69, 0.16);
}

h1 {
    margin: 16px 0 22px;
    font-size: clamp(28px, 4.6vw, 42px);
    line-height: 1.1;
    letter-spacing: -1.7px;
    font-weight: 800;
    overflow-wrap: anywhere;
}

.domain-card {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
    padding: 20px 22px;
    margin: 0 0 22px;
    border: 1px solid var(--line);
    border-radius: 20px;
    background: var(--white);
    box-shadow: var(--shadow);
    flex-wrap: wrap;
}

.domain-left {
    display: flex;
    align-items: center;
    gap: 14px;
    min-width: 0;
    flex: 1;
}

.domain-badge {
    width: 44px;
    height: 44px;
    border-radius: 13px;
    background: #e9f6fc;
    color: #16658c;
    display: grid;
    place-items: center;
    flex: none;
}

.domain-badge svg {
    width: 21px;
    height: 21px;
    stroke: currentColor;
    fill: none;
    stroke-width: 1.9;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.domain-info { min-width: 0; }

.domain-link {
    display: inline-block;
    font-size: 18px;
    font-weight: 800;
    letter-spacing: -0.4px;
    color: var(--ink);
    overflow-wrap: anywhere;
}

.domain-link:hover { color: var(--green-deep); }

.domain-meta {
    margin-top: 2px;
    color: var(--muted);
    font-size: 12px;
}

.visit-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 11px 19px;
    border-radius: 999px;
    background: var(--ink);
    color: var(--white);
    font-size: 13px;
    font-weight: 700;
    white-space: nowrap;
    transition: transform 0.2s, background 0.2s;
}

.visit-btn span { color: var(--green); }
.visit-btn:hover { background: #2b2d27; transform: translateY(-1px); }

.content-card {
    padding: clamp(20px, 3.6vw, 30px);
    border: 1px solid var(--line);
    border-radius: 20px;
    background: var(--white);
}

.content-label {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    margin: 0 0 12px;
    color: var(--muted);
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.15px;
    text-transform: uppercase;
}

.content-label:before {
    content: "";
    width: 16px;
    height: 3px;
    border-radius: 99px;
    background: var(--peach);
}

article {
    color: #34362f;
    font-size: 15px;
    line-height: 1.75;
    overflow-wrap: anywhere;
    white-space: pre-wrap;
}

/* COMPACT CUPX FOOTER */

footer {
    border-top: 1px solid var(--line);
    background: var(--paper);
    padding: 11px 0;
    margin-top: auto;
}

.footer-wrap {
    width: min(var(--width), calc(100% - 36px));
    margin: 0 auto;
}

.footer-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px 18px;
    flex-wrap: wrap;
}

.footer-left {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    color: var(--muted);
}

.footer-brand-link {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    color: var(--ink);
    font-size: 13px;
    font-weight: 800;
    letter-spacing: -0.4px;
}

.footer-brand-link img {
    width: 19px;
    height: 19px;
    object-fit: contain;
}

.footer-sep { color: #b9bbb2; }

.footer-links {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 15px;
    color: #555750;
    font-size: 12px;
    font-weight: 600;
}

.footer-links a:hover { color: var(--ink); }
.footer-handle { color: var(--muted); }

@media (max-width: 580px) {
    .site-header { height: 60px; padding: 0 14px; }
    .brand-mark { width: 32px; height: 32px; }
    .brand-copy strong { font-size: 14px; }
    .back-link { padding: 7px 11px; font-size: 12px; }
    main { width: calc(100% - 28px); padding: 24px 0 44px; }
    .domain-card { padding: 16px; border-radius: 16px; }
    .visit-btn { width: 100%; }
    .content-card { padding: 16px; border-radius: 16px; }
    .footer-row { justify-content: center; text-align: center; }
    .footer-links { justify-content: center; gap: 6px 12px; }
}
</style>
</head>

<body>
<div class="topline"></div>

<header class="site-header">
    <a class="brand" href="../index.html" aria-label="OpenNIC Search home">
        <img class="brand-mark" src="../favicon.png" alt="OpenNIC Search logo">
        <span class="brand-copy">
            <strong>OpenNIC Search</strong>
            <small>CupX / Search</small>
        </span>
    </a>
    <a class="back-link" href="../index.html"><span aria-hidden="true">←</span> Back to search</a>
</header>

<main>
    <div class="eyebrow"><i></i> OpenNIC domain record · .__TLD__</div>

    <h1>__TITLE__</h1>

    <section class="domain-card">
        <div class="domain-left">
            <span class="domain-badge" aria-hidden="true">
                <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>
            </span>
            <div class="domain-info">
                <a class="domain-link"
                   href="__URL__"
                   rel="nofollow noopener noreferrer">
                    __DOMAIN__
                </a>
                <div class="domain-meta">
                    Opens the actual OpenNIC website in this tab.
                </div>
            </div>
        </div>
        <a class="visit-btn"
           href="__URL__"
           rel="nofollow noopener noreferrer">
            Visit site <span aria-hidden="true">↗</span>
        </a>
    </section>

    <section class="content-card">
        <div class="content-label">Indexed snapshot</div>
        <article>__TEXT__</article>
    </section>
</main>

__FOOTER__

<script>
(function () {
    var yearEl = document.getElementById("year");
    if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();
</script>

</body>
</html>
"""


# ---------------------------------------------------------
# GOOGLE-STYLE CUPX HOMEPAGE (always-visible native search box)
# ---------------------------------------------------------

INDEX_TEMPLATE = r"""<!doctype html>
<html lang="en">

<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f8f8f5">
<meta name="description" content="Search websites across the OpenNIC alternative DNS network. Built by CupX Corporation.">

<title>OpenNIC Search — CupX</title>

<link rel="icon" type="image/png" href="./favicon.png">
<link rel="icon" type="image/svg+xml" href="./favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="pagefind/pagefind-ui.css">

<style>
:root {
    color-scheme: light;
    --ink: #11120f;
    --muted: #696b65;
    --paper: #f8f8f5;
    --white: #ffffff;
    --line: #e8e9e3;
    --green: #42d045;
    --green-deep: #258e2a;
    --blue: #76d0fa;
    --peach: #fbc494;
    --yellow: #fdfa4a;
    --shadow: 0 18px 48px rgba(25, 29, 20, 0.11);
    --shadow-sm: 0 2px 10px rgba(25, 29, 20, 0.06);
    --width: 1160px;

    /* Pagefind theme overrides */
    --pagefind-ui-scale: 1;
    --pagefind-ui-primary: #258e2a;
    --pagefind-ui-text: #11120f;
    --pagefind-ui-background: #ffffff;
    --pagefind-ui-border: #e8e9e3;
    --pagefind-ui-tag: #f0f3ec;
    --pagefind-ui-border-width: 1px;
    --pagefind-ui-border-radius: 16px;
    --pagefind-ui-font: "DM Sans", Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }

body {
    margin: 0;
    min-height: 100vh;
    background: var(--paper);
    color: var(--ink);
    font-family: "DM Sans", Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    font-size: 14px;
    line-height: 1.5;
    display: flex;
    flex-direction: column;
    -webkit-font-smoothing: antialiased;
}

a { color: inherit; text-decoration: none; }
button, input { font: inherit; }

/* TOP 4-COLOR CUPX BAR */

.topline {
    height: 4px;
    background: linear-gradient(90deg, var(--green) 0 25%, var(--blue) 25% 50%, var(--peach) 50% 75%, var(--yellow) 75%);
}

/* GOOGLE-STYLE TOP NAVIGATION */

.topbar {
    height: 58px;
    padding: 0 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    position: relative;
    z-index: 30;
}

.nav-left,
.nav-right {
    display: flex;
    align-items: center;
    gap: 18px;
}

.nav-right { gap: 10px; }

.nav-link {
    font-size: 13px;
    font-weight: 600;
    color: #3f423b;
    padding: 6px 5px;
    border-radius: 6px;
    transition: color 0.16s;
}

.nav-link:hover {
    color: var(--ink);
    text-decoration: underline;
    text-underline-offset: 3px;
}

/* ICON BUTTONS */

.icon-button {
    width: 40px;
    height: 40px;
    border: 1px solid transparent;
    border-radius: 50%;
    background: transparent;
    display: grid;
    place-items: center;
    cursor: pointer;
    color: #3f423b;
    transition: background 0.16s, border-color 0.16s;
}

.icon-button:hover,
.pop-wrap.open > .icon-button {
    background: rgba(17, 18, 15, 0.08);
}

.apps-icon {
    width: 17px;
    height: 17px;
    display: grid;
    grid-template-columns: repeat(3, 4px);
    grid-template-rows: repeat(3, 4px);
    gap: 2.5px;
}

.apps-icon i {
    width: 4px;
    height: 4px;
    border-radius: 1.5px;
    background: #3d4039;
}

.apps-icon i:nth-child(1) { background: #2ea836; }
.apps-icon i:nth-child(3) { background: #36a9e1; }
.apps-icon i:nth-child(7) { background: #e89b5a; }
.apps-icon i:nth-child(9) { background: #c9c412; }

.avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: var(--ink);
    color: var(--yellow);
    font-weight: 800;
    font-size: 14px;
    display: grid;
    place-items: center;
    box-shadow: 0 2px 8px rgba(17, 18, 15, 0.16);
}

/* CLICK-ONLY POPOVERS (Google.com behavior — never close on mouse move) */

.pop-wrap { position: relative; }

.popover {
    display: none;
    position: absolute;
    z-index: 50;
    right: 0;
    top: calc(100% + 8px);
    background: var(--white);
    border: 1px solid var(--line);
    border-radius: 22px;
    box-shadow: var(--shadow);
    padding: 18px;
}

.pop-wrap.open .popover {
    display: block;
}

/* PROFILE CARD */

.profile-card {
    width: 290px;
    text-align: center;
}

.profile-avatar {
    width: 62px;
    height: 62px;
    margin: 6px auto 12px;
    border-radius: 50%;
    background: var(--ink);
    color: var(--yellow);
    display: grid;
    place-items: center;
    font-size: 28px;
    font-weight: 800;
}

.profile-name {
    font-size: 16px;
    font-weight: 800;
    letter-spacing: -0.3px;
}

.profile-email {
    color: var(--muted);
    font-size: 13px;
    margin-top: 2px;
}

.manage {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin: 16px 0 12px;
    padding: 9px 20px;
    border: 1px solid var(--line);
    border-radius: 999px;
    background: var(--paper);
    color: var(--ink);
    font-size: 13px;
    font-weight: 700;
    transition: border-color 0.16s, background 0.16s;
}

.manage:hover {
    border-color: var(--ink);
    background: var(--white);
}

.profile-foot {
    border-top: 1px solid var(--line);
    padding-top: 11px;
    color: var(--muted);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

/* CUPX 9-DOT APPS LAUNCHER */

.apps-card {
    width: min(334px, calc(100vw - 24px));
    padding: 16px;
}

.apps-heading {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.65px;
    text-transform: uppercase;
    color: var(--ink);
    margin: 0 4px 12px;
}

.apps-heading i {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--green);
}

.apps-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
}

.app-item {
    min-width: 0;
    border-radius: 14px;
    padding: 11px 5px;
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    border: 1px solid transparent;
    transition: background 0.16s, border-color 0.16s, transform 0.16s;
}

.app-item:hover {
    background: var(--paper);
    border-color: var(--line);
    transform: translateY(-1px);
}

.app-icon-box {
    width: 44px;
    height: 44px;
    border-radius: 13px;
    background: var(--paper);
    border: 1px solid var(--line);
    display: grid;
    place-items: center;
    overflow: hidden;
    flex: none;
}

.app-icon-box img {
    width: 30px;
    height: 30px;
    object-fit: contain;
    display: block;
}

.app-icon-box.ai-bg {
    background: #fcfbd4;
    border-color: #ece9a2;
    color: #11120f;
}

.app-icon-box.gh-bg {
    background: var(--ink);
    border-color: var(--ink);
    color: #ffffff;
}

.app-icon-box svg {
    width: 24px;
    height: 24px;
    display: block;
}

.app-icon-fallback {
    font-size: 16px;
    font-weight: 800;
    color: var(--ink);
}

.app-name {
    font-size: 12px;
    font-weight: 700;
    color: var(--ink);
    line-height: 1.2;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 100%;
}

/* GOOGLE-STYLE CENTERPIECE */

main {
    width: 100%;
    max-width: 720px;
    margin: 0 auto;
    padding: clamp(68px, 16vh, 148px) 20px 54px;
    text-align: center;
    flex: 1;
    transition: padding-top 0.18s ease;
}

body.has-query main {
    padding-top: 22px;
}

.brand-lockup {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    margin-bottom: 26px;
}

body.has-query .brand-lockup {
    flex-direction: row;
    justify-content: center;
    gap: 12px;
    margin-bottom: 18px;
}

.hero-logo {
    width: 88px;
    height: 88px;
    object-fit: contain;
    mix-blend-mode: multiply;
    transition: width 0.18s, height 0.18s;
}

body.has-query .hero-logo {
    width: 44px;
    height: 44px;
}

.brand {
    font-size: clamp(38px, 7vw, 60px);
    font-weight: 800;
    letter-spacing: -2.9px;
    line-height: 1.02;
    margin: 0;
    color: var(--ink);
    transition: font-size 0.18s;
}

body.has-query .brand {
    font-size: clamp(24px, 4vw, 32px);
    letter-spacing: -1.4px;
}

.brand .highlight {
    position: relative;
    display: inline-block;
    z-index: 1;
    white-space: nowrap;
}

.brand .highlight:after {
    content: "";
    position: absolute;
    z-index: -1;
    left: -2px;
    right: -2px;
    bottom: 2px;
    height: 12px;
    background: var(--yellow);
    transform: rotate(-1.3deg);
    border-radius: 4px;
}

body.has-query .brand .highlight:after {
    height: 7px;
    bottom: 1px;
}

.brand-sub {
    margin: 0;
    color: var(--muted);
    font-size: 12.5px;
    font-weight: 600;
    letter-spacing: 0.15px;
}

body.has-query .brand-sub {
    display: none;
}

/* ALWAYS-VISIBLE GOOGLE-STYLE SEARCH BOX */

.search-form {
    position: relative;
    width: 100%;
    max-width: 584px;
    margin: 0 auto;
    text-align: left;
}

.search-box {
    position: relative;
    display: flex;
    align-items: center;
    height: 50px;
    width: 100%;
    background: var(--white);
    border: 1px solid #d9dcd2;
    border-radius: 999px;
    box-shadow: var(--shadow-sm);
    padding: 0 10px 0 18px;
    transition: border-color 0.18s, box-shadow 0.18s;
}

.search-box:hover {
    border-color: #c5cac0;
    box-shadow: 0 4px 16px rgba(25, 29, 20, 0.08);
}

.search-box:focus-within {
    border-color: var(--green);
    box-shadow: 0 0 0 4px rgba(66, 208, 69, 0.14), 0 6px 20px rgba(25, 29, 20, 0.08);
}

.search-icon {
    width: 19px;
    height: 19px;
    stroke: #767a70;
    fill: none;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
    flex: none;
    margin-right: 12px;
}

#search-input {
    flex: 1;
    min-width: 0;
    height: 100%;
    border: 0;
    outline: 0;
    background: transparent;
    color: var(--ink);
    font-size: 16px;
    font-weight: 500;
    padding: 0;
}

#search-input::placeholder {
    color: #93968c;
    font-weight: 400;
}

#search-input::-webkit-search-cancel-button {
    display: none;
}

.clear-btn {
    display: none;
    width: 32px;
    height: 32px;
    border: 0;
    border-radius: 50%;
    background: transparent;
    color: var(--muted);
    font-size: 20px;
    line-height: 1;
    cursor: pointer;
    place-items: center;
    flex: none;
}

.clear-btn.visible {
    display: grid;
}

.clear-btn:hover {
    background: rgba(17, 18, 15, 0.07);
    color: var(--ink);
}

/* ACTION BUTTONS (Google-style) */

.search-actions {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 10px;
    margin-top: 24px;
    flex-wrap: wrap;
}

.action-btn {
    min-height: 38px;
    padding: 0 18px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: transform 0.14s, background 0.14s, border-color 0.14s, box-shadow 0.14s;
}

.action-btn.primary {
    border: 1px solid var(--ink);
    background: var(--ink);
    color: var(--white);
}

.action-btn.primary .arrow { color: var(--green); }

.action-btn.primary:hover {
    background: #2b2d27;
    border-color: #2b2d27;
    box-shadow: 0 4px 12px rgba(17, 18, 15, 0.14);
}

.action-btn.secondary {
    border: 1px solid var(--line);
    background: var(--white);
    color: var(--ink);
}

.action-btn.secondary:hover {
    border-color: #c2c5ba;
    background: #fafae8;
    box-shadow: 0 2px 8px rgba(17, 18, 15, 0.06);
}

#search-status {
    font-size: 12px;
    color: var(--muted);
    min-height: 18px;
    margin-top: 12px;
}

/* SEARCH HISTORY DROPDOWN */

.search-history {
    display: none;
    position: absolute;
    z-index: 25;
    left: 0;
    right: 0;
    top: calc(100% + 6px);
    background: var(--white);
    border: 1px solid var(--line);
    border-radius: 18px;
    box-shadow: var(--shadow);
    padding: 6px 0;
    overflow: hidden;
}

.search-history.visible { display: block; }

.history-head {
    padding: 7px 18px;
    color: var(--muted);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--line);
    margin-bottom: 4px;
}

.history-clear {
    border: 0;
    background: none;
    color: var(--green-deep);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    padding: 2px 4px;
}

.history-clear:hover { text-decoration: underline; }

.history-row {
    width: 100%;
    display: flex;
    align-items: center;
    padding: 0 10px 0 6px;
    transition: background 0.14s;
}

.history-row:hover { background: var(--paper); }

.history-pick {
    flex: 1;
    min-width: 0;
    border: 0;
    background: transparent;
    text-align: left;
    padding: 9px 12px;
    display: flex;
    align-items: center;
    gap: 11px;
    color: var(--ink);
    font-size: 14px;
    cursor: pointer;
}

.history-pick span:last-child {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.history-symbol { color: var(--muted); font-size: 13px; }

.history-row .remove {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    color: var(--muted);
    border: 0;
    background: transparent;
    cursor: pointer;
    font-size: 17px;
    display: grid;
    place-items: center;
}

.history-row .remove:hover {
    background: rgba(17, 18, 15, 0.08);
    color: var(--ink);
}

/* PAGEFIND RESULTS (Pagefind's duplicate input hidden; driven by #search-input) */

#pagefind-host {
    width: 100%;
    max-width: 680px;
    margin: 22px auto 0;
    text-align: left;
}

#pagefind-host .pagefind-ui__search-input,
#pagefind-host .pagefind-ui__search-clear,
#pagefind-host .pagefind-ui__form:before {
    position: absolute !important;
    width: 1px !important;
    height: 1px !important;
    padding: 0 !important;
    margin: -1px !important;
    overflow: hidden !important;
    clip: rect(0, 0, 0, 0) !important;
    white-space: nowrap !important;
    border: 0 !important;
}

#pagefind-host .pagefind-ui__drawer {
    gap: 18px !important;
}

#pagefind-host .pagefind-ui__filter-panel {
    padding: 14px 16px !important;
    border: 1px solid var(--line) !important;
    border-radius: 16px !important;
    background: var(--white) !important;
}

#pagefind-host .pagefind-ui__filter-name {
    font-size: 11px !important;
    font-weight: 800 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.7px !important;
    color: var(--ink) !important;
}

#pagefind-host .pagefind-ui__filter-checkbox:checked {
    background-color: var(--green-deep) !important;
    border-color: var(--green-deep) !important;
}

#pagefind-host .pagefind-ui__message {
    font-size: 13px !important;
    color: var(--muted) !important;
    font-weight: 600 !important;
    padding: 6px 2px 12px !important;
}

#pagefind-host .pagefind-ui__result {
    border: 1px solid var(--line) !important;
    border-radius: 16px !important;
    padding: 16px 18px !important;
    margin: 0 0 11px !important;
    background: var(--white) !important;
    transition: border-color 0.16s, transform 0.16s, box-shadow 0.16s !important;
}

#pagefind-host .pagefind-ui__result:hover {
    border-color: #c7dbc5 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 20px rgba(25, 29, 20, 0.05) !important;
}

#pagefind-host .pagefind-ui__result-title {
    margin: 0 0 5px !important;
}

#pagefind-host .pagefind-ui__result-link {
    color: var(--ink) !important;
    font-size: 16px !important;
    font-weight: 800 !important;
    letter-spacing: -0.25px !important;
    text-decoration: none !important;
}

#pagefind-host .pagefind-ui__result-link:hover {
    color: var(--green-deep) !important;
    text-decoration: underline !important;
}

#pagefind-host .pagefind-ui__result-excerpt {
    color: #4f524a !important;
    font-size: 13.5px !important;
    line-height: 1.55 !important;
}

#pagefind-host .pagefind-ui__result-excerpt mark {
    background: rgba(253, 250, 74, 0.6) !important;
    color: var(--ink) !important;
    padding: 0 3px !important;
    border-radius: 4px !important;
}

#pagefind-host .pagefind-ui__result-nested {
    margin-top: 9px !important;
    padding-left: 12px !important;
    border-left: 2px solid var(--blue) !important;
}

#pagefind-host .pagefind-ui__button {
    margin-top: 12px !important;
    border: 1px solid var(--line) !important;
    border-radius: 999px !important;
    background: var(--white) !important;
    color: var(--ink) !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    padding: 10px 18px !important;
    cursor: pointer !important;
}

#pagefind-host .pagefind-ui__button:hover {
    border-color: var(--ink) !important;
}

/* COMPACT CUPX FOOTER (~50% height) */

footer {
    border-top: 1px solid var(--line);
    background: var(--paper);
    padding: 11px 0;
    margin-top: auto;
}

.footer-wrap {
    width: min(var(--width), calc(100% - 36px));
    margin: 0 auto;
}

.footer-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px 18px;
    flex-wrap: wrap;
}

.footer-left {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    color: var(--muted);
}

.footer-brand-link {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    color: var(--ink);
    font-size: 13px;
    font-weight: 800;
    letter-spacing: -0.4px;
}

.footer-brand-link img {
    width: 19px;
    height: 19px;
    object-fit: contain;
}

.footer-sep { color: #b9bbb2; }

.footer-links {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 15px;
    color: #555750;
    font-size: 12px;
    font-weight: 600;
}

.footer-links a:hover { color: var(--ink); }
.footer-handle { color: var(--muted); }

/* MOBILE */

@media (max-width: 580px) {
    .topbar { height: 54px; padding: 0 14px; }
    .nav-left { gap: 12px; }
    .nav-right { gap: 5px; }
    .nav-link { font-size: 12px; }
    .icon-button { width: 36px; height: 36px; }
    .avatar { width: 30px; height: 30px; font-size: 13px; }
    main { padding: 52px 14px 40px; }
    .hero-logo { width: 72px; height: 72px; }
    .brand { letter-spacing: -2.2px; }
    .brand .highlight:after { height: 9px; }
    .search-box { height: 48px; padding-left: 15px; }
    #search-input { font-size: 15px; }
    .profile-card { width: min(280px, calc(100vw - 24px)); }
    .footer-row { justify-content: center; text-align: center; }
    .footer-links { justify-content: center; gap: 6px 12px; }
}
</style>
</head>

<body>
<div class="topline"></div>

<!-- GOOGLE-STYLE TOP NAVIGATION -->

<header class="topbar">
    <nav class="nav-left" aria-label="Primary links">
        <a class="nav-link" href="https://cupx.in/about" target="_blank" rel="noopener noreferrer">About</a>
        <a class="nav-link" href="https://cupx.in/privacy" target="_blank" rel="noopener noreferrer">Privacy</a>
    </nav>

    <nav class="nav-right" aria-label="CupX links">
        <a class="nav-link"
           href="https://cupmail.qzz.io"
           target="_blank"
           rel="noopener noreferrer">
            Mail
        </a>

        <!-- CUPX 9-DOT APPS LAUNCHER (click only) -->

        <div class="pop-wrap" id="apps-wrap">
            <button class="icon-button"
                    id="apps-button"
                    type="button"
                    aria-label="CupX apps"
                    aria-haspopup="true"
                    aria-expanded="false">
                <span class="apps-icon" aria-hidden="true">
                    <i></i><i></i><i></i>
                    <i></i><i></i><i></i>
                    <i></i><i></i><i></i>
                </span>
            </button>

            <div class="popover apps-card"
                 role="dialog"
                 aria-label="CupX ecosystem">
                <div class="apps-heading"><i></i> CupX Ecosystem</div>
                <div id="apps-list" class="apps-grid"></div>
            </div>
        </div>

        <!-- PROFILE F (click only) -->

        <div class="pop-wrap" id="profile-wrap">
            <button class="icon-button"
                    id="profile-button"
                    type="button"
                    aria-label="Faisal Muzaffar profile"
                    aria-haspopup="true"
                    aria-expanded="false">
                <span class="avatar">F</span>
            </button>

            <div class="popover profile-card"
                 role="dialog"
                 aria-label="Profile card">
                <div class="profile-avatar">F</div>
                <div class="profile-name">Faisal Muzaffar</div>
                <div class="profile-email">leadership@cupx.in</div>
                <a class="manage"
                   href="https://auth.cupx.in"
                   target="_blank"
                   rel="noopener noreferrer">
                    Manage account
                </a>
                <div class="profile-foot">CupX Corporation</div>
            </div>
        </div>
    </nav>
</header>

<!-- GOOGLE-STYLE SEARCH CENTERPIECE -->

<main>
    <div class="brand-lockup">
        <img class="hero-logo" src="./favicon.png" alt="OpenNIC Search logo">
        <h1 class="brand">OpenNIC <span class="highlight">Search</span></h1>
        <p class="brand-sub">by CupX Corporation</p>
    </div>

    <!-- ALWAYS-VISIBLE NATIVE SEARCH BOX -->

    <form class="search-form" id="search-form" role="search" autocomplete="off">
        <div class="search-box">
            <svg class="search-icon" viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="11" cy="11" r="7"/>
                <path d="M20 20l-4.2-4.2"/>
            </svg>
            <input type="search"
                   id="search-input"
                   name="q"
                   placeholder="Search OpenNIC websites…"
                   aria-label="Search OpenNIC websites"
                   autocomplete="off"
                   autocapitalize="off"
                   spellcheck="false">
            <button type="button"
                    id="clear-button"
                    class="clear-btn"
                    aria-label="Clear search">×</button>
        </div>
        <div class="search-history" id="search-history" role="listbox"></div>
    </form>

    <div class="search-actions">
        <button class="action-btn primary" id="search-button" type="button">
            OpenNIC Search <span class="arrow" aria-hidden="true">↗</span>
        </button>
        <button class="action-btn secondary" id="lucky-button" type="button">
            I'm Feeling Lucky
        </button>
    </div>

    <div id="search-status" aria-live="polite"></div>

    <!-- PAGEFIND RESULTS MOUNT (input hidden, driven by #search-input) -->
    <div id="pagefind-host"></div>
</main>

<!-- COMPACT FOOTER -->

__FOOTER__

<!-- PAGEFIND -->

<script src="pagefind/pagefind-ui.js"></script>

<script>
(() => {

    const HISTORY_KEY = "opennic-search-history-v1";
    const HISTORY_LIMIT = 20;

    // Indexed detail pages list for empty-query "I'm Feeling Lucky"
    const DISCOVER_PAGES = __DISCOVER_PAGES__;

    // Curated CupX Ecosystem apps in order of importance
    // Real website URLs + real official icons (1 GitHub account tile)
    const CUPX_APPS = [
        {
            name: "CupX",
            url: "https://cupx.in",
            icon: "https://cupx.in/favicon.svg"
        },
        {
            name: "Tools",
            url: "https://tools.cupx.in",
            icon: "https://tools.cupx.in/favicon.png"
        },
        {
            name: "hzz",
            url: "https://hzz.cupx.in",
            icon: "https://hzz.cupx.in/favicon.png"
        },
        {
            name: "Library",
            url: "https://library.cupx.in",
            icon: "https://library.cupx.in/library.svg"
        },
        {
            name: "CupMail",
            url: "https://cupmail.qzz.io",
            icon: "https://cupx.in/mail/mail.webp"
        },
        {
            name: "LLM Council",
            url: "https://ai.cupx.in",
            boxClass: "ai-bg",
            svg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z"/></svg>'
        },
        {
            name: "Media",
            url: "https://media.cupx.in",
            icon: "https://media.cupx.in/favicon.png"
        },
        {
            name: "Mirage",
            url: "https://mirage.cupx.in",
            icon: "https://mirage.cupx.in/favicon.svg"
        },
        {
            name: "GitHub",
            url: "https://github.com/erfaisal",
            boxClass: "gh-bg",
            svg: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56 0-.28-.01-1.02-.02-2-3.2.7-3.88-1.54-3.88-1.54-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.62 1.58.23 2.75.11 3.04.74.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.39-5.25 5.67.41.35.78 1.05.78 2.12 0 1.53-.01 2.76-.01 3.14 0 .31.21.68.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z"/></svg>'
        }
    ];

    // -----------------------------------------
    // DYNAMIC YEAR
    // -----------------------------------------

    const yearEl = document.getElementById("year");
    if (yearEl) {
        yearEl.textContent = String(new Date().getFullYear());
    }

    // -----------------------------------------
    // SEARCH HISTORY
    // -----------------------------------------

    function readHistory() {
        try {
            const value = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
            return Array.isArray(value)
                ? value.filter(item => typeof item === "string")
                : [];
        } catch (_) {
            return [];
        }
    }

    function saveHistory(query) {
        const value = query.trim();
        if (!value) return;

        const next = [
            value,
            ...readHistory().filter(
                item => item.toLowerCase() !== value.toLowerCase()
            )
        ].slice(0, HISTORY_LIMIT);

        try {
            localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
        } catch (_) {}
    }

    // -----------------------------------------
    // URL QUERY SYNC (?q=...)
    // -----------------------------------------

    function syncQueryUrl(query) {
        try {
            const url = new URL(window.location.href);
            const trimmed = (query || "").trim();
            if (trimmed) {
                url.searchParams.set("q", trimmed);
            } else {
                url.searchParams.delete("q");
            }
            window.history.replaceState(null, "", url.pathname + url.search + url.hash);
        } catch (_) {}
    }

    // -----------------------------------------
    // CLICK-ONLY POPOVERS (Google.com behavior)
    // -----------------------------------------

    function closeAllPopovers() {
        document.querySelectorAll(".pop-wrap.open")
            .forEach(el => el.classList.remove("open"));
        document.querySelectorAll(".pop-wrap > button")
            .forEach(btn => btn.setAttribute("aria-expanded", "false"));
    }

    function setupMenus() {
        ["apps", "profile"].forEach(kind => {
            const wrap = document.getElementById(kind + "-wrap");
            const button = document.getElementById(kind + "-button");

            button.addEventListener("click", event => {
                event.stopPropagation();
                const isOpen = wrap.classList.contains("open");
                closeAllPopovers();
                if (!isOpen) {
                    wrap.classList.add("open");
                    button.setAttribute("aria-expanded", "true");
                }
            });
        });

        document.addEventListener("click", event => {
            if (!event.target.closest(".pop-wrap")) {
                closeAllPopovers();
            }
        });

        document.addEventListener("keydown", event => {
            if (event.key === "Escape") {
                closeAllPopovers();
            }
        });
    }

    // -----------------------------------------
    // CURATED CUPX APPS (real icons)
    // -----------------------------------------

    function loadApps() {
        const host = document.getElementById("apps-list");
        if (!host) return;
        host.replaceChildren();

        CUPX_APPS.forEach(app => {
            const item = document.createElement("a");
            item.className = "app-item";
            item.href = app.url;
            item.target = "_blank";
            item.rel = "noopener noreferrer";

            const box = document.createElement("span");
            box.className = "app-icon-box" + (app.boxClass ? " " + app.boxClass : "");

            if (app.icon) {
                const img = document.createElement("img");
                img.src = app.icon;
                img.alt = app.name;
                img.loading = "lazy";
                img.decoding = "async";
                img.addEventListener("error", () => {
                    const fallback = document.createElement("span");
                    fallback.className = "app-icon-fallback";
                    fallback.textContent = app.name.slice(0, 1).toUpperCase();
                    box.replaceChildren(fallback);
                });
                box.appendChild(img);
            } else if (app.svg) {
                box.innerHTML = app.svg;
            } else {
                const fallback = document.createElement("span");
                fallback.className = "app-icon-fallback";
                fallback.textContent = app.name.slice(0, 1).toUpperCase();
                box.appendChild(fallback);
            }

            const name = document.createElement("span");
            name.className = "app-name";
            name.textContent = app.name;

            item.append(box, name);
            host.appendChild(item);
        });
    }

    // -----------------------------------------
    // SEARCH + PAGEFIND BRIDGE
    // -----------------------------------------

    function setNativeValue(inputEl, val) {
        const setter = Object.getOwnPropertyDescriptor(
            window.HTMLInputElement.prototype,
            "value"
        ).set;
        setter.call(inputEl, val);
        inputEl.dispatchEvent(new Event("input", { bubbles: true }));
    }

    function setupSearch() {
        const form = document.getElementById("search-form");
        const input = document.getElementById("search-input");
        const clearBtn = document.getElementById("clear-button");
        const historyBox = document.getElementById("search-history");
        const statusEl = document.getElementById("search-status");
        const pfHost = document.getElementById("pagefind-host");

        let pfInput = null;
        let lastLuckyQuery = "";

        // Mount PagefindUI if available (its input is visually hidden; #search-input drives it)
        if (typeof PagefindUI !== "undefined") {
            try {
                new PagefindUI({
                    element: "#pagefind-host",
                    showSubResults: true,
                    showImages: false,
                    showEmptyFilters: false
                });
                pfInput = pfHost.querySelector(".pagefind-ui__search-input");
                if (pfInput) {
                    pfInput.setAttribute("tabindex", "-1");
                    pfInput.setAttribute("aria-hidden", "true");
                }

                // Open result detail pages in a new tab (2nd tab; website opens in that same 2nd tab)
                const setLinksNewTab = () => {
                    pfHost.querySelectorAll(".pagefind-ui__result-link").forEach(link => {
                        link.target = "_blank";
                        link.rel = "noopener noreferrer";
                    });
                };
                new MutationObserver(setLinksNewTab).observe(pfHost, {
                    childList: true,
                    subtree: true
                });
                setLinksNewTab();
            } catch (err) {
                console.error("Pagefind init failed:", err);
                pfInput = null;
            }
        }

        function updateUiState() {
            const val = input.value.trim();
            clearBtn.classList.toggle("visible", input.value.length > 0);
            document.body.classList.toggle("has-query", val.length > 0);
        }

        function runSearch(query, options) {
            const opts = options || {};
            const q = (query || "").trim();
            statusEl.textContent = "";
            updateUiState();

            if (opts.commit) {
                syncQueryUrl(q);
                if (q) saveHistory(q);
                historyBox.classList.remove("visible");
            }

            if (pfInput) {
                setNativeValue(pfInput, q);
                lastLuckyQuery = q;
            } else if (q && opts.commit) {
                statusEl.textContent = "Search index is not built in this local preview yet. It works automatically when deployed via GitHub Actions.";
            }
        }

        function renderHistory(filter) {
            const items = readHistory()
                .filter(query =>
                    !filter ||
                    query.toLowerCase().includes(filter.toLowerCase())
                )
                .slice(0, 7);

            historyBox.replaceChildren();

            if (!items.length) {
                historyBox.classList.remove("visible");
                return;
            }

            const heading = document.createElement("div");
            heading.className = "history-head";

            const label = document.createElement("span");
            label.textContent = "Recent searches";

            const clear = document.createElement("button");
            clear.type = "button";
            clear.className = "history-clear";
            clear.textContent = "Clear history";

            clear.addEventListener("click", () => {
                try { localStorage.removeItem(HISTORY_KEY); } catch (_) {}
                renderHistory(input.value);
            });

            heading.append(label, clear);
            historyBox.appendChild(heading);

            items.forEach(query => {
                const row = document.createElement("div");
                row.className = "history-row";

                const pick = document.createElement("button");
                pick.type = "button";
                pick.className = "history-pick";

                const symbol = document.createElement("span");
                symbol.className = "history-symbol";
                symbol.textContent = "◷";

                const text = document.createElement("span");
                text.textContent = query;

                pick.append(symbol, text);

                pick.addEventListener("click", () => {
                    input.value = query;
                    runSearch(query, { commit: true });
                    input.focus();
                });

                const remove = document.createElement("button");
                remove.type = "button";
                remove.className = "remove";
                remove.textContent = "×";
                remove.setAttribute("aria-label", "Remove search");

                remove.addEventListener("click", () => {
                    try {
                        localStorage.setItem(
                            HISTORY_KEY,
                            JSON.stringify(
                                readHistory().filter(item => item !== query)
                            )
                        );
                    } catch (_) {}
                    renderHistory(input.value);
                });

                row.append(pick, remove);
                historyBox.appendChild(row);
            });

            historyBox.classList.add("visible");
        }

        // Input events
        input.addEventListener("focus", () => renderHistory(input.value.trim()));

        input.addEventListener("input", () => {
            const val = input.value;
            runSearch(val, { commit: false });
            renderHistory(val.trim());
        });

        input.addEventListener("keydown", event => {
            if (event.key === "Escape") {
                historyBox.classList.remove("visible");
            }
        });

        clearBtn.addEventListener("click", () => {
            input.value = "";
            runSearch("", { commit: true });
            input.focus();
        });

        form.addEventListener("submit", event => {
            event.preventDefault();
            if (!input.value.trim()) {
                input.focus();
                return;
            }
            runSearch(input.value, { commit: true });
        });

        document.addEventListener("click", event => {
            if (!form.contains(event.target)) {
                historyBox.classList.remove("visible");
            }
        });

        // Search button
        document.getElementById("search-button").addEventListener("click", () => {
            if (!input.value.trim()) {
                input.focus();
                return;
            }
            runSearch(input.value, { commit: true });
            input.focus();
        });

        // I'M FEELING LUCKY:
        // - Empty query -> open a random indexed OpenNIC site in a new tab (2nd tab)
        // - Non-empty query -> open top Pagefind match immediately in a new tab
        document.getElementById("lucky-button").addEventListener("click", () => {
            const query = input.value.trim();

            if (!query) {
                if (!Array.isArray(DISCOVER_PAGES) || !DISCOVER_PAGES.length) {
                    statusEl.textContent = "No indexed pages available to explore yet.";
                    return;
                }
                const pick = DISCOVER_PAGES[Math.floor(Math.random() * DISCOVER_PAGES.length)];
                const tab = window.open(pick, "_blank", "noopener,noreferrer");
                if (!tab) {
                    statusEl.textContent = "Allow pop-ups to open a random OpenNIC site.";
                } else {
                    statusEl.textContent = "";
                }
                return;
            }

            if (!pfInput) {
                statusEl.textContent = "Search index is not built in this local preview yet.";
                return;
            }

            saveHistory(query);
            syncQueryUrl(query);
            historyBox.classList.remove("visible");

            // Check if results for this exact query are already rendered
            const existingFirst = pfHost.querySelector(".pagefind-ui__result-link");
            if (lastLuckyQuery === query && existingFirst && existingFirst.href) {
                const tab = window.open(existingFirst.href, "_blank", "noopener,noreferrer");
                if (!tab) {
                    statusEl.textContent = "Allow pop-ups for this site to use I'm Feeling Lucky.";
                } else {
                    statusEl.textContent = "";
                }
                return;
            }

            // Open blank tab synchronously to satisfy popup blockers
            const luckyTab = window.open("about:blank", "_blank");
            if (!luckyTab) {
                statusEl.textContent = "Allow pop-ups for this site to use I'm Feeling Lucky.";
                return;
            }
            try { luckyTab.opener = null; } catch (_) {}

            statusEl.textContent = "Finding the best match…";

            const previousHref = existingFirst ? existingFirst.href : "";
            let finished = false;

            const finish = url => {
                if (finished) return;
                finished = true;
                observer.disconnect();
                clearTimeout(timeout);

                if (url) {
                    luckyTab.location.href = url;
                    statusEl.textContent = "";
                } else {
                    luckyTab.close();
                    statusEl.textContent = "No matching result found. Try another search.";
                }
            };

            const inspect = () => {
                if (finished) return;
                const first = pfHost.querySelector(".pagefind-ui__result-link");
                if (first && first.href && first.href !== previousHref) {
                    finish(first.href);
                    return;
                }
                const msg = pfHost.querySelector(".pagefind-ui__message");
                if (msg && /no results/i.test(msg.textContent || "")) {
                    finish(null);
                }
            };

            const observer = new MutationObserver(inspect);
            observer.observe(pfHost, { childList: true, subtree: true });

            lastLuckyQuery = query;
            setNativeValue(pfInput, query);

            const timeout = setTimeout(() => {
                const first = pfHost.querySelector(".pagefind-ui__result-link");
                finish(first && first.href ? first.href : null);
            }, 3500);
        });

        // AUTO-SEARCH FROM ?q=... (e.g. /search?q=opennic or /?q=opennic)
        const initialQuery = new URLSearchParams(window.location.search).get("q");
        if (initialQuery && initialQuery.trim()) {
            const q = initialQuery.trim();
            input.value = q;
            updateUiState();
            saveHistory(q);
            setTimeout(() => {
                runSearch(q, { commit: false });
            }, 0);
        }
    }

    // -----------------------------------------
    // INITIALIZE
    // -----------------------------------------

    document.addEventListener("DOMContentLoaded", () => {
        setupMenus();
        loadApps();
        setupSearch();
    });

})();
</script>

</body>
</html>
"""


# ---------------------------------------------------------
# FAVICON FALLBACK (SVG)
# ---------------------------------------------------------

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="18" fill="#11120f"/>
<circle cx="24" cy="28" r="10" fill="none" stroke="#76d0fa" stroke-width="4.5"/>
<circle cx="40" cy="28" r="10" fill="none" stroke="#42d045" stroke-width="4.5"/>
<path d="M47 36l8 10" stroke="#fdfa4a" stroke-width="5" stroke-linecap="round"/>
</svg>
"""


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def safe_filename(domain):
    return re.sub(r"[^a-zA-Z0-9.-]", "_", domain) + ".html"


def build_footer(year):
    return CUPX_FOOTER_TEMPLATE.replace("__YEAR__", str(year))


def make_domain_page(page, year):
    title = html.escape(page.get("title") or page["domain"])
    tld = html.escape(page.get("tld", ""))
    url = html.escape(page["url"], quote=True)
    domain = html.escape(page["domain"])
    text = html.escape(page.get("text", ""))

    output = PAGE_TEMPLATE

    replacements = {
        "__TITLE__": title,
        "__TLD__": tld,
        "__URL__": url,
        "__DOMAIN__": domain,
        "__TEXT__": text,
        "__FOOTER__": build_footer(year),
    }

    for placeholder, value in replacements.items():
        output = output.replace(placeholder, value)

    return output


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():
    os.makedirs(PUBLIC_DIR, exist_ok=True)
    os.makedirs(PUBLIC_PAGES_DIR, exist_ok=True)
    os.makedirs(PUBLIC_SEARCH_DIR, exist_ok=True)

    current_year = datetime.now(timezone.utc).year

    if not os.path.isdir(PAGES_DIR):
        print("No crawled pages found yet. Run crawl.py first.")
        pages = []
    else:
        pages = sorted(
            filename
            for filename in os.listdir(PAGES_DIR)
            if filename.endswith(".json")
        )

    count = 0
    discover_pages = []

    for filename in pages:
        source = os.path.join(PAGES_DIR, filename)

        with open(source, "r", encoding="utf-8") as file:
            page = json.load(file)

        out_name = safe_filename(page["domain"])
        output_path = os.path.join(PUBLIC_PAGES_DIR, out_name)

        with open(output_path, "w", encoding="utf-8") as file:
            file.write(make_domain_page(page, current_year))

        discover_pages.append(f"pages/{out_name}")
        count += 1

    # Generate homepage
    index_html = (
        INDEX_TEMPLATE
        .replace("__DISCOVER_PAGES__", json.dumps(discover_pages))
        .replace("__FOOTER__", build_footer(current_year))
    )

    with open(
        os.path.join(PUBLIC_DIR, "index.html"),
        "w",
        encoding="utf-8"
    ) as file:
        file.write(index_html)

    # Generate /search?q=... redirect shim
    with open(
        os.path.join(PUBLIC_SEARCH_DIR, "index.html"),
        "w",
        encoding="utf-8"
    ) as file:
        file.write(SEARCH_REDIRECT_TEMPLATE)

    # Copy local favicon.png if present so GitHub Pages deploys it
    favicon_png_copied = False
    if os.path.isfile(ROOT_FAVICON_PNG):
        shutil.copy2(ROOT_FAVICON_PNG, os.path.join(PUBLIC_DIR, "favicon.png"))
        favicon_png_copied = True

    # Generate lightweight SVG fallback favicon
    with open(
        os.path.join(PUBLIC_DIR, "favicon.svg"),
        "w",
        encoding="utf-8"
    ) as file:
        file.write(FAVICON)

    print(
        f"Generated {count} domain detail pages, homepage, /search redirect, favicon.svg"
        + (" and copied favicon.png." if favicon_png_copied else ".")
    )


if __name__ == "__main__":
    main()
