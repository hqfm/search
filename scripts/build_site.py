
"""
OpenNIC Search static site generator.

Generates:
- public/index.html: Search homepage
- public/pages/*.html: Individual domain detail pages
- public/favicon.svg: Search engine favicon

Pagefind indexing is performed separately by GitHub Actions.
"""

import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "..", "data")
PAGES_DIR = os.path.join(DATA_DIR, "pages")
PUBLIC_DIR = os.path.join(HERE, "..", "public")
PUBLIC_PAGES_DIR = os.path.join(PUBLIC_DIR, "pages")


# ---------------------------------------------------------
# INDIVIDUAL DOMAIN PAGE
# ---------------------------------------------------------

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ | OpenNIC Search</title>
<meta data-pagefind-filter="tld[content]" content="__TLD__">
<meta name="robots" content="noindex">

<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    background: #fff;
    color: #202124;
    font: 16px/1.65 Arial, sans-serif;
}

header {
    padding: 22px max(24px, calc((100% - 900px) / 2));
    border-bottom: 1px solid #eee;
}

header a {
    color: #1a73e8;
    text-decoration: none;
    font-weight: 600;
}

main {
    max-width: 820px;
    margin: 54px auto;
    padding: 0 24px;
}

.eyebrow {
    color: #5f6368;
    font-size: 13px;
    letter-spacing: .08em;
    text-transform: uppercase;
}

h1 {
    font-size: clamp(28px, 5vw, 42px);
    line-height: 1.2;
    margin: 10px 0 22px;
    overflow-wrap: anywhere;
}

.domain-card {
    border: 1px solid #dadce0;
    border-radius: 18px;
    padding: 22px;
    margin: 24px 0;
}

.domain-link {
    font-size: 19px;
    font-weight: 650;
    color: #1a73e8;
    overflow-wrap: anywhere;
}

.domain-meta {
    color: #5f6368;
    font-size: 14px;
    margin-top: 6px;
}

article {
    color: #3c4043;
    overflow-wrap: anywhere;
}

footer {
    max-width: 820px;
    margin: 80px auto 28px;
    padding: 0 24px;
    color: #5f6368;
    font-size: 13px;
}

@media(max-width:600px) {
    main { margin: 32px auto; }
    .domain-card { padding: 17px; }
}
</style>
</head>

<body>

<header>
    <a href="../index.html">⌕ OpenNIC Search</a>
</header>

<main>
    <div class="eyebrow">OpenNIC domain record · .__TLD__</div>

    <h1>__TITLE__</h1>

    <section class="domain-card">
        <a class="domain-link"
           href="__URL__"
           target="_blank"
           rel="nofollow noopener noreferrer">
            __DOMAIN__ ↗
        </a>

        <div class="domain-meta">
            Opens the actual website in a new tab.
        </div>
    </section>

    <article>__TEXT__</article>
</main>

<footer>
    OpenNIC Search · Independent project by CupX Ecosystems.
    Not affiliated with the OpenNIC Project.
</footer>

</body>
</html>
"""


# ---------------------------------------------------------
# HOMEPAGE
# ---------------------------------------------------------

INDEX_TEMPLATE = r"""<!doctype html>
<html lang="en">

<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ffffff">

<meta name="description"
content="Search websites across the OpenNIC alternative DNS network.">

<title>OpenNIC Search</title>

<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="stylesheet" href="pagefind/pagefind-ui.css">

<style>

:root {
    color-scheme: light;
    --ink: #202124;
    --muted: #5f6368;
    --line: #dadce0;
    --blue: #1a73e8;
    --soft: #f8f9fa;
    --shadow: 0 8px 28px rgba(60,64,67,.16);
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    min-height: 100vh;
    background: #fff;
    color: var(--ink);
    font: 14px/1.5 Arial, Helvetica, sans-serif;
    display: flex;
    flex-direction: column;
}

a {
    color: inherit;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

/* TOP NAVIGATION */

.topbar {
    height: 64px;
    padding: 0 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.nav-left,
.nav-right {
    display: flex;
    align-items: center;
    gap: 22px;
}

.nav-link,
.mail-link {
    font-size: 13px;
    color: #3c4043;
}

.nav-right {
    gap: 17px;
}

/* ICON BUTTONS */

.icon-button {
    width: 40px;
    height: 40px;
    border: 0;
    border-radius: 50%;
    background: transparent;
    display: grid;
    place-items: center;
    cursor: pointer;
    color: #5f6368;
}

.icon-button:hover {
    background: #f0f2f5;
}

.apps-icon {
    width: 19px;
    height: 19px;
    display: grid;
    grid-template-columns: repeat(3, 4px);
    grid-template-rows: repeat(3, 4px);
    gap: 3px;
}

.apps-icon i {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #5f6368;
}

.avatar {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: #4285f4;
    color: white;
    font-weight: 600;
    font-size: 17px;
    display: grid;
    place-items: center;
}

/* POPOVERS */

.pop-wrap {
    position: relative;
}

.popover {
    display: none;
    position: absolute;
    z-index: 20;
    right: 0;
    top: 48px;
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 18px;
    box-shadow: var(--shadow);
    padding: 18px;
}

.pop-wrap:hover .popover,
.pop-wrap:focus-within .popover,
.pop-wrap.open .popover {
    display: block;
}

/* PROFILE CARD */

.profile-card {
    width: 310px;
    text-align: center;
}

.profile-avatar {
    width: 66px;
    height: 66px;
    margin: 8px auto 12px;
    border-radius: 50%;
    background: #4285f4;
    color: #fff;
    display: grid;
    place-items: center;
    font-size: 32px;
    font-weight: 600;
}

.profile-name {
    font-size: 16px;
    font-weight: 600;
}

.profile-email {
    color: var(--muted);
    font-size: 13px;
    margin-top: 3px;
}

.manage {
    display: inline-block;
    margin: 18px 0 8px;
    padding: 9px 22px;
    border: 1px solid var(--line);
    border-radius: 22px;
    color: var(--blue);
    font-weight: 600;
}

.profile-foot {
    border-top: 1px solid #eee;
    padding-top: 12px;
    color: var(--muted);
    font-size: 12px;
}

/* CUPX APPS */

.apps-card {
    width: min(350px, calc(100vw - 28px));
    max-height: 420px;
    overflow: auto;
}

.apps-heading {
    font-weight: 600;
    margin: 0 0 14px;
}

.apps-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
}

.app-item {
    min-width: 0;
    border-radius: 12px;
    padding: 12px 6px;
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 7px;
}

.app-item:hover {
    background: #f3f6fc;
    text-decoration: none;
}

.app-icon {
    width: 42px;
    height: 42px;
    border-radius: 13px;
    background: #eef3fd;
    color: #2457a6;
    display: grid;
    place-items: center;
    font-weight: 700;
    font-size: 17px;
}

.app-name {
    font-size: 12px;
    font-weight: 600;
    overflow-wrap: anywhere;
}

.app-desc {
    font-size: 10px;
    color: var(--muted);
    line-height: 1.3;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.app-status {
    font-size: 12px;
    color: var(--muted);
    padding: 16px 4px;
    text-align: center;
}

/* SEARCH HOMEPAGE */

main {
    width: 100%;
    max-width: 760px;
    margin: clamp(70px, 15vh, 145px) auto 50px;
    padding: 0 24px;
    text-align: center;
    flex: 1;
}

.brand {
    font-size: clamp(42px, 8vw, 66px);
    font-weight: 500;
    letter-spacing: -3px;
    margin: 0 0 12px;
    color: #202124;
}

.brand .open {
    color: #4285f4;
}

.brand .nic {
    color: #34a853;
}

.tagline {
    color: var(--muted);
    font-size: 14px;
    margin: 0 0 30px;
}

/* PAGEFIND */

#search {
    max-width: 620px;
    margin: 0 auto;
    text-align: left;
}

#search .pagefind-ui__form {
    position: relative;
}

#search .pagefind-ui__search-input {
    height: 50px !important;
    border: 1px solid var(--line) !important;
    border-radius: 28px !important;
    padding: 0 48px !important;
    font-size: 16px !important;
    box-shadow: none !important;
    background: white !important;
    color: var(--ink) !important;
}

#search .pagefind-ui__search-input:hover,
#search .pagefind-ui__search-input:focus {
    box-shadow: 0 1px 6px rgba(32,33,36,.2) !important;
    border-color: transparent !important;
    outline: none;
}

#search .pagefind-ui__search-clear {
    display: none;
}

#search .pagefind-ui__result-link {
    color: #1a0dab !important;
}

#search .pagefind-ui__result {
    border-bottom: 1px solid #eee !important;
    padding: 18px 0 !important;
}

#search .pagefind-ui__message {
    display: none;
}

.search-actions {
    display: flex;
    justify-content: center;
    gap: 12px;
    margin: 25px 0 0;
}

.action-btn {
    border: 1px solid transparent;
    background: #f8f9fa;
    color: #3c4043;
    border-radius: 5px;
    padding: 10px 17px;
    font-size: 14px;
    cursor: pointer;
}

.action-btn:hover {
    border-color: #dadce0;
    box-shadow: 0 1px 1px rgba(0,0,0,.08);
}

#lucky-status {
    font-size: 12px;
    color: var(--muted);
    min-height: 18px;
    margin-top: 12px;
}

/* SEARCH HISTORY */

.search-history {
    display: none;
    position: absolute;
    z-index: 15;
    left: 0;
    right: 0;
    top: 54px;
    background: #fff;
    border: 1px solid #e5e7eb;
    border-radius: 0 0 18px 18px;
    box-shadow: var(--shadow);
    padding: 8px 0;
}

.search-history.visible {
    display: block;
}

.history-row {
    width: 100%;
    border: 0;
    background: white;
    text-align: left;
    padding: 10px 18px;
    display: flex;
    align-items: center;
    gap: 12px;
    color: #3c4043;
    cursor: pointer;
}

.history-row:hover {
    background: #f8f9fa;
}

.history-row .remove {
    margin-left: auto;
    color: #80868b;
    border: 0;
    background: transparent;
    cursor: pointer;
    font-size: 17px;
}

.history-head {
    padding: 8px 18px;
    color: var(--muted);
    font-size: 12px;
    display: flex;
    justify-content: space-between;
}

.history-clear {
    border: 0;
    background: none;
    color: var(--blue);
    cursor: pointer;
}

/* FOOTER */

footer {
    border-top: 1px solid #eee;
    background: #f8f9fa;
    color: var(--muted);
    padding: 17px 30px;
    font-size: 13px;
}

.footer-row {
    max-width: 1200px;
    margin: auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
}

.footer-links {
    display: flex;
    gap: 22px;
}

/* MOBILE */

@media(max-width:600px) {
    .topbar {
        padding: 0 14px;
        height: 58px;
    }

    .nav-left,
    .nav-right {
        gap: 12px;
    }

    .nav-link,
    .mail-link {
        font-size: 12px;
    }

    .brand {
        letter-spacing: -2px;
    }

    main {
        margin-top: 95px;
    }

    .footer-row {
        justify-content: center;
        text-align: center;
    }

    .footer-links {
        width: 100%;
        justify-content: center;
    }

    .profile-card {
        width: 290px;
    }
}

</style>
</head>

<body>

<!-- TOP NAVIGATION -->

<header class="topbar">

    <nav class="nav-left" aria-label="Main navigation">
        <a class="nav-link" href="https://cupx.in/about">About</a>
        <a class="nav-link" href="https://cupx.in/privacy">Privacy</a>
    </nav>

    <nav class="nav-right" aria-label="CupX links">

        <a class="mail-link"
           href="https://cupmail.qzz.io"
           target="_blank"
           rel="noopener noreferrer">
            Mail
        </a>

        <!-- CUPX APPS -->

        <div class="pop-wrap" id="apps-wrap">

            <button class="icon-button"
                    id="apps-button"
                    aria-label="CupX apps"
                    aria-expanded="false">

                <span class="apps-icon" aria-hidden="true">
                    <i></i><i></i><i></i>
                    <i></i><i></i><i></i>
                    <i></i><i></i><i></i>
                </span>

            </button>

            <div class="popover apps-card"
                 role="dialog"
                 aria-label="CupX applications">

                <p class="apps-heading">CupX applications</p>

                <div id="apps-list" class="apps-grid">
                    <div class="app-status">
                        Loading public CupX projects…
                    </div>
                </div>

            </div>
        </div>

        <!-- PROFILE -->

        <div class="pop-wrap" id="profile-wrap">

            <button class="icon-button"
                    id="profile-button"
                    aria-label="Faisal Muzaffar profile"
                    aria-expanded="false">

                <span class="avatar">F</span>

            </button>

            <div class="popover profile-card"
                 role="dialog"
                 aria-label="Profile card">

                <div class="profile-avatar">F</div>

                <div class="profile-name">
                    Faisal Muzaffar
                </div>

                <div class="profile-email">
                    leadership@cupx.in
                </div>

                <a class="manage"
                   href="https://auth.cupx.in"
                   target="_blank"
                   rel="noopener noreferrer">
                    Manage account
                </a>

                <div class="profile-foot">
                    CupX Ecosystems
                </div>

            </div>
        </div>

    </nav>
</header>


<!-- SEARCH -->

<main>

    <h1 class="brand">
        <span class="open">Open</span><span class="nic">NIC</span> Search
    </h1>

    <p class="tagline">
        Explore websites across the OpenNIC alternative DNS network.
    </p>

    <div id="search"></div>

    <div class="search-actions">

        <button class="action-btn" id="search-button" type="button">
            Search
        </button>

        <button class="action-btn" id="lucky-button" type="button">
            I'm Feeling Lucky
        </button>

    </div>

    <div id="lucky-status" aria-live="polite"></div>

</main>


<!-- FOOTER -->

<footer>

    <div class="footer-row">

        <div>
            © 2026 CupX Ecosystems. All rights reserved.
        </div>

        <div class="footer-links">
            <a href="https://cupx.in/about">About</a>
            <a href="https://cupx.in/privacy">Privacy</a>
            <a href="https://cupx.in">CupX</a>
        </div>

    </div>

</footer>


<!-- PAGEFIND -->

<script src="pagefind/pagefind-ui.js"></script>

<script>

(() => {

    const HISTORY_KEY = "opennic-search-history-v1";
    const HISTORY_LIMIT = 20;

    // -----------------------------------------
    // SEARCH HISTORY
    // -----------------------------------------

    function readHistory() {
        try {
            const value = JSON.parse(
                localStorage.getItem(HISTORY_KEY) || "[]"
            );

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
            localStorage.setItem(
                HISTORY_KEY,
                JSON.stringify(next)
            );
        } catch (_) {}
    }


    // -----------------------------------------
    // PROFILE AND APP MENUS
    // -----------------------------------------

    function setupMenus() {

        ["apps", "profile"].forEach(kind => {

            const wrap = document.getElementById(kind + "-wrap");
            const button = document.getElementById(kind + "-button");

            button.addEventListener("click", event => {

                event.stopPropagation();

                const opening = !wrap.classList.contains("open");

                document.querySelectorAll(".pop-wrap.open")
                    .forEach(element => element.classList.remove("open"));

                wrap.classList.toggle("open", opening);

                button.setAttribute(
                    "aria-expanded",
                    String(opening)
                );

            });

            wrap.addEventListener("mouseenter", () => {
                wrap.classList.add("open");
                button.setAttribute("aria-expanded", "true");
            });

            wrap.addEventListener("mouseleave", () => {
                wrap.classList.remove("open");
                button.setAttribute("aria-expanded", "false");
            });

        });

        document.addEventListener("click", event => {

            if (!event.target.closest(".pop-wrap")) {

                document.querySelectorAll(".pop-wrap.open")
                    .forEach(element => element.classList.remove("open"));

                document.querySelectorAll(".pop-wrap > button")
                    .forEach(element =>
                        element.setAttribute("aria-expanded", "false")
                    );
            }

        });

    }


    // -----------------------------------------
    // CUPX PUBLIC APPLICATIONS
    // -----------------------------------------

    async function loadApps() {

        const host = document.getElementById("apps-list");
        const cacheKey = "cupx-public-apps-v1";

        try {

            let repos = null;

            try {

                const cached = JSON.parse(
                    localStorage.getItem(cacheKey) || "null"
                );

                if (
                    cached &&
                    cached.savedAt &&
                    Date.now() - cached.savedAt < 86400000 &&
                    Array.isArray(cached.repos)
                ) {
                    repos = cached.repos;
                }

            } catch (_) {}

            if (!repos) {

                const response = await fetch(
                    "https://api.github.com/orgs/cupxco/repos?type=public&sort=updated&per_page=100",
                    {
                        headers: {
                            "Accept": "application/vnd.github+json"
                        }
                    }
                );

                if (!response.ok) {
                    throw new Error("GitHub returned " + response.status);
                }

                const data = await response.json();

                repos = data
                    .filter(repo =>
                        !repo.archived &&
                        !repo.fork &&
                        (
                            repo.homepage ||
                            (repo.topics || []).some(topic =>
                                ["app", "product", "website", "service"].includes(topic)
                            )
                        )
                    )
                    .map(repo => ({
                        name: repo.name,
                        description: repo.description || "CupX project",
                        url: repo.homepage || repo.html_url,
                        github: repo.html_url
                    }))
                    .slice(0, 18);

                try {
                    localStorage.setItem(
                        cacheKey,
                        JSON.stringify({
                            savedAt: Date.now(),
                            repos
                        })
                    );
                } catch (_) {}

            }

            if (!repos.length) {

                host.innerHTML =
                    '<div class="app-status">No public applications are listed yet.</div>';

                return;
            }

            host.innerHTML = "";

            repos.forEach(repo => {

                const item = document.createElement("a");

                let destination = repo.github;

                try {
                    const candidate = new URL(repo.url);

                    if (candidate.protocol === "https:") {
                        destination = candidate.href;
                    }

                } catch (_) {}

                item.className = "app-item";
                item.href = destination;
                item.target = "_blank";
                item.rel = "noopener noreferrer";

                const icon = document.createElement("span");
                icon.className = "app-icon";
                icon.textContent = repo.name.slice(0, 1).toUpperCase();

                const name = document.createElement("span");
                name.className = "app-name";
                name.textContent = repo.name;

                const description = document.createElement("span");
                description.className = "app-desc";
                description.textContent = repo.description;

                item.append(icon, name, description);
                host.appendChild(item);

            });

        } catch (_) {

            host.innerHTML =
                '<div class="app-status">' +
                'CupX apps could not load right now. ' +
                '<a href="https://github.com/cupxco" target="_blank" rel="noopener noreferrer">' +
                'Browse CupX on GitHub</a>.</div>';

        }

    }


    // -----------------------------------------
    // PAGEFIND SEARCH
    // -----------------------------------------

    function setupSearch() {

        if (typeof PagefindUI === "undefined") {
            console.error("Pagefind could not load.");
            return;
        }

        new PagefindUI({
            element: "#search",
            showSubResults: true,
            showImages: false,
            showEmptyFilters: false
        });

        const root = document.getElementById("search");

        const input = root.querySelector(
            ".pagefind-ui__search-input"
        );

        if (!input) return;

        input.setAttribute("autocomplete", "off");
        input.setAttribute("placeholder", "Search OpenNIC domains");
        input.setAttribute("aria-label", "Search OpenNIC domains");

        const form = root.querySelector("form");

        if (!form) return;

        // HISTORY DROPDOWN

        const historyBox = document.createElement("div");

        historyBox.className = "search-history";
        historyBox.setAttribute("role", "listbox");

        form.appendChild(historyBox);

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

                try {
                    localStorage.removeItem(HISTORY_KEY);
                } catch (_) {}

                renderHistory(input.value);

            });

            heading.append(label, clear);
            historyBox.appendChild(heading);

            items.forEach(query => {

                const row = document.createElement("div");
                row.className = "history-row";

                const pick = document.createElement("button");
                pick.type = "button";
                pick.className = "history-row";
                pick.style.flex = "1";

                const symbol = document.createElement("span");
                symbol.textContent = "◷";

                const text = document.createElement("span");
                text.textContent = query;

                pick.append(symbol, text);

                pick.addEventListener("click", () => {

                    input.value = query;
                    historyBox.classList.remove("visible");

                    input.dispatchEvent(
                        new Event("input", { bubbles: true })
                    );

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


        input.addEventListener("focus", () => {
            renderHistory(input.value);
        });

        input.addEventListener("input", () => {
            renderHistory(input.value.trim());
        });

        input.addEventListener("keydown", event => {

            if (event.key === "Escape") {
                historyBox.classList.remove("visible");
            }

            if (event.key === "Enter" && input.value.trim()) {

                saveHistory(input.value);
                historyBox.classList.remove("visible");

            }

        });

        form.addEventListener("submit", () => {

            saveHistory(input.value);
            historyBox.classList.remove("visible");

        });

        document.addEventListener("click", event => {

            if (!form.contains(event.target)) {
                historyBox.classList.remove("visible");
            }

        });


        // OPEN RESULT DETAILS IN NEW TAB

        function setResultLinksToNewTab() {

            root.querySelectorAll(".pagefind-ui__result-link")
                .forEach(link => {

                    link.target = "_blank";
                    link.rel = "noopener noreferrer";

                });

        }

        const resultObserver = new MutationObserver(
            setResultLinksToNewTab
        );

        resultObserver.observe(root, {
            childList: true,
            subtree: true
        });

        setResultLinksToNewTab();


        // SEARCH BUTTON

        document.getElementById("search-button")
            .addEventListener("click", () => {

                if (!input.value.trim()) {
                    input.focus();
                    return;
                }

                saveHistory(input.value);
                historyBox.classList.remove("visible");

                input.dispatchEvent(
                    new Event("input", { bubbles: true })
                );

                input.focus();

            });


        // I'M FEELING LUCKY

        document.getElementById("lucky-button")
            .addEventListener("click", () => {

                const query = input.value.trim();
                const status = document.getElementById("lucky-status");

                if (!query) {
                    status.textContent = "Enter a search first.";
                    input.focus();
                    return;
                }

                saveHistory(query);
                historyBox.classList.remove("visible");

                // Open synchronously to avoid popup blockers.
                const luckyTab = window.open("about:blank", "_blank");

                if (!luckyTab) {
                    status.textContent =
                        "Allow pop-ups for this site to use I'm Feeling Lucky.";
                    return;
                }

                try {
                    luckyTab.opener = null;
                } catch (_) {}

                status.textContent = "Finding the best match…";

                const previousFirst = root.querySelector(
                    ".pagefind-ui__result-link"
                );

                const previousHref = previousFirst
                    ? previousFirst.href
                    : "";

                let finished = false;
                let changed = false;

                const finish = (url) => {

                    if (finished) return;

                    finished = true;
                    observer.disconnect();
                    clearInterval(check);
                    clearTimeout(timeout);

                    if (url) {
                        luckyTab.location.href = url;
                        status.textContent = "";
                    } else {
                        luckyTab.close();
                        status.textContent =
                            "No matching result found. Try another search.";
                    }

                };

                const findResult = () => {

                    if (finished) return;

                    const first = root.querySelector(
                        ".pagefind-ui__result-link"
                    );

                    if (!first || !first.href) return;

                    if (first.href !== previousHref) {
                        changed = true;
                    }

                    if (changed) {
                        finish(first.href);
                    }

                };

                const observer = new MutationObserver(() => {
                    findResult();
                });

                observer.observe(root, {
                    childList: true,
                    subtree: true
                });

                input.dispatchEvent(
                    new Event("input", { bubbles: true })
                );

                const check = setInterval(findResult, 200);

                const timeout = setTimeout(() => {

                    // Same first result is valid if it was already displayed.
                    const first = root.querySelector(
                        ".pagefind-ui__result-link"
                    );

                    if (first && first.href && previousHref === first.href) {
                        finish(first.href);
                    } else {
                        finish(null);
                    }

                }, 5000);

            });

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
# FAVICON
# ---------------------------------------------------------

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="18" fill="#4285f4"/>
<path d="M18 17h30v8H27v8h18v8H27v8h-9z" fill="#fff"/>
<circle cx="48" cy="47" r="5" fill="#34a853"/>
</svg>
"""


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def safe_filename(domain):
    return re.sub(r"[^a-zA-Z0-9.-]", "_", domain) + ".html"


def make_domain_page(page):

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

    if not os.path.isdir(PAGES_DIR):

        print(
            "No crawled pages found yet. "
            "Run crawl.py first."
        )

        pages = []

    else:

        pages = sorted(
            filename
            for filename in os.listdir(PAGES_DIR)
            if filename.endswith(".json")
        )

    count = 0

    for filename in pages:

        source = os.path.join(PAGES_DIR, filename)

        with open(source, "r", encoding="utf-8") as file:
            page = json.load(file)

        output_path = os.path.join(
            PUBLIC_PAGES_DIR,
            safe_filename(page["domain"])
        )

        with open(output_path, "w", encoding="utf-8") as file:
            file.write(make_domain_page(page))

        count += 1

    # Generate homepage

    with open(
        os.path.join(PUBLIC_DIR, "index.html"),
        "w",
        encoding="utf-8"
    ) as file:

        file.write(INDEX_TEMPLATE)

    # Generate favicon

    with open(
        os.path.join(PUBLIC_DIR, "favicon.svg"),
        "w",
        encoding="utf-8"
    ) as file:

        file.write(FAVICON)

    print(
        f"Generated {count} domain detail pages, "
        "homepage and favicon."
    )


if __name__ == "__main__":
    main()
