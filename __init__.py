# -*- coding: utf-8 -*-
"""Aurora Dashboard — a calm, Apple-style dashboard for Anki.

Decks screen: greeting, today ring, KPI tiles, deck list, 30-day activity and
7-day forecast. Deck overview: due ring, retention/hard/mature/recall tiles,
card states, 14-day activity. Plus a small Pomodoro timer in the top bar.
"""

import os

from aqt import mw, gui_hooks, dialogs
from aqt.qt import QAction, QMenu
from aqt.deckbrowser import DeckBrowser, DeckBrowserBottomBar
from aqt.overview import Overview, OverviewBottomBar
from aqt.toolbar import TopToolbar

from . import deckbrowser, overview
from .pomodoro import Pomodoro

ADDON = __name__
ADDON_DIR = os.path.dirname(__file__)
CSS_PATH = os.path.join(ADDON_DIR, "web", "aurora.css")

mw.addonManager.setWebExports(ADDON, r"web/.*\.(css|js)$")


def _cfg():
    return mw.addonManager.getConfig(ADDON) or {}


def _set_cfg(cfg):
    mw.addonManager.writeConfig(ADDON, cfg)


pomodoro = Pomodoro(_cfg, _set_cfg)


# ---------------------------------------------------------------------------
# Styling: one stylesheet, a body class per screen, set before first paint.
# ---------------------------------------------------------------------------
def _screen(context):
    if isinstance(context, DeckBrowser):
        return "deckbrowser"
    if isinstance(context, Overview):
        return "overview"
    if isinstance(context, TopToolbar):
        return "top-toolbar"
    if isinstance(context, (DeckBrowserBottomBar, OverviewBottomBar)):
        return "bottom-toolbar"
    return None


def on_webview_will_set_content(web_content, context):
    screen = _screen(context)
    if not screen:
        return
    version = int(os.path.getmtime(CSS_PATH)) if os.path.exists(CSS_PATH) else 0
    web_content.css.append(f"/_addons/{ADDON}/web/aurora.css?v={version}")
    if screen == "overview" and mw.col and 'id="ax-overview"' not in web_content.body:
        try:
            web_content.body = overview.render(mw.col)
        except Exception as e:  # fall back to Anki's own overview
            print(f"Aurora overview: {e}")
    web_content.body = (f"<script>document.body.classList.add('aurora','{screen}');</script>"
                        + web_content.body)


def on_deck_browser_will_render(deck_browser, content):
    try:
        content.stats = deckbrowser.render(mw.col)
    except Exception as e:  # keep Anki's own line if anything fails
        print(f"Aurora deck browser: {e}")


# ---------------------------------------------------------------------------
# Pomodoro in the top bar
# ---------------------------------------------------------------------------
def on_toolbar_links(links, toolbar):
    if _cfg().get("pomodoro_enabled", True):
        links.append(pomodoro.link_html())


def on_js_message(handled, message, context):
    if message == "aurora:pomo":
        pomodoro.toggle()
        return True, None
    if message == "aurora:hard" and mw.col:
        name = mw.col.decks.current()["name"].replace('"', '\\"')
        dialogs.open("Browser", mw, search=(f'"deck:{name}" prop:lapses>=8',))
        return True, None
    return handled


def _setup_menu():
    menu = QMenu("Aurora", mw)
    for text, slot in (("Pomodoro: start / pause", pomodoro.toggle),
                       ("Pomodoro: reset", pomodoro.reset),
                       ("Pomodoro: set lengths…", pomodoro.set_lengths)):
        action = QAction(text, mw)
        action.triggered.connect(slot)
        menu.addAction(action)
    mw.form.menuTools.addMenu(menu)


# ---------------------------------------------------------------------------
# Finished deck: Anki loads its own "congrats" page here, which skips
# webview_will_set_content. Draw the normal overview page instead, so the
# dashboard above takes over. Anki's page stays as the fallback.
# ---------------------------------------------------------------------------
_orig_finished = getattr(Overview, "_show_finished_screen", None)


def _show_finished_screen(self, *args, **kwargs):
    try:
        # Render here so a failure falls back to Anki's page instead of a blank one.
        self.web.stdHtml(overview.render(mw.col), context=self)
    except Exception as e:
        print(f"Aurora finished screen: {e}")
        if _orig_finished:
            _orig_finished(self, *args, **kwargs)


if _orig_finished:
    Overview._show_finished_screen = _show_finished_screen


gui_hooks.webview_will_set_content.append(on_webview_will_set_content)
gui_hooks.deck_browser_will_render_content.append(on_deck_browser_will_render)
gui_hooks.top_toolbar_did_init_links.append(on_toolbar_links)
gui_hooks.webview_did_receive_js_message.append(on_js_message)
_setup_menu()
