# -*- coding: utf-8 -*-
"""Deck overview: header with due ring, KPI tiles, card states, activity."""

import datetime
from html import escape

from . import stats, ui


def render(col):
    deck = col.decks.current()
    did = deck["id"]
    dids = list(col.decks.deck_and_child_ids(did))
    parts = deck["name"].split("::")
    crumb = " › ".join(escape(p) for p in parts[:-1]) or "Deck"
    title = escape(parts[-1])

    new, learn, review = (int(n) for n in col.sched.counts())
    due = new + learn + review
    cs = stats.card_states(col, dids)
    ret30, answers = stats.retention(col, 30, dids, reviews_only=False)
    recall, recall_n = stats.retention(col, 30, dids, reviews_only=True)
    hist = stats.daily_reviews(col, 14, dids)

    # ---- hero ----
    eta = stats.estimate_seconds(stats.time_model(col), new, learn, review)
    if due:
        sub = (f"{cs['total']} cards <span class='ax-dot'>·</span> {due} due today "
               f"<span class='ax-dot'>·</span> ≈ {stats.minutes(eta)}")
    else:
        nd = stats.next_due(col, dids, new_waiting=cs["new"] > 0)
        when = {None: "nothing scheduled", 0: "more later today", 1: "next cards tomorrow"}.get(
            nd, f"next cards in {nd} days")
        sub = f"{cs['total']} cards <span class='ax-dot'>·</span> done for today <span class='ax-dot'>·</span> {when}"
    ring = ui.ring([(new, "var(--ax-new)"), (learn, "var(--ax-learn)"), (review, "var(--ax-due)")],
                   due, "due today" if due else "all clear", f"New {new} · Learn {learn} · Review {review}")
    if due:
        actions = (f'<button class="ax-cta" onclick="pycmd(\'study\')">'
                   f'{ui.icon("play", "ax-cta-ico")}Start Study<kbd>Space</kbd><kbd>↵</kbd></button>')
    else:
        actions = (f'<button class="ax-cta" onclick="pycmd(\'studymore\')">'
                   f'{ui.icon("done", "ax-cta-ico")}Custom Study</button>')
        if cs["buried"]:
            actions += (f'<button class="ax-ghost" onclick="pycmd(\'unbury\')">'
                        f'Unbury {cs["buried"]}</button>')
    hero = (f'<section class="ax-card ax-hero"><div class="ax-hero-text"><div class="ax-kicker">{crumb}</div>'
            f'<h1>{title}</h1><p>{sub}</p>{ui.legend(new, learn, review)}'
            f'<div class="ax-actions">{actions}</div></div>{ring}</section>')

    # ---- tiles ----
    if recall is None or recall_n < 20:
        mood, mood_cls = "Not rated yet", "neutral"
        recall_sub = f"{recall_n}/20 reviews · 30 d"
    elif recall >= 85:
        mood, mood_cls = "Confident", "good"
        recall_sub = f"{recall:g}% recalled · 30 d"
    elif recall >= 70:
        mood, mood_cls = "Practicing", "ok"
        recall_sub = f"{recall:g}% recalled · 30 d"
    else:
        mood, mood_cls = "Needs work", "bad"
        recall_sub = f"{recall:g}% recalled · 30 d"
    hard_info = escape("Cards you have forgotten 8 or more times. "
                       "<button class='ax-ghost ax-small' onclick=\"pycmd('aurora:hard')\">Show hard cards</button>")
    tiles = "".join([
        ui.tile("ret", "ret", "Retention", f"{round(ret30)}<small>%</small>" if ret30 is not None else "–", "last 30 days",
                info=escape("Share of all answers (learning and review) in the last 30 days that were not “Again”.")),
        ui.tile("streak", "hard", "Hard cards", cs["hard"], "8+ lapses", info=hard_info),
        ui.tile("done", "mature", "Mature", cs["mature"], "interval ≥ 21 d",
                info=escape("Cards with an interval of at least 21 days. They still get reviewed, just less often.")),
        ui.tile(f"next ax-mood-{mood_cls}", "recall", "Recall", f'<span class="ax-mood">{mood}</span>', recall_sub,
                info=escape("Review answers in the last 30 days that were not “Again”. Confident from 85 %, "
                            "practicing from 70 %, needs work below. Shown after 20 reviews.")),
    ])
    kpis = (f'<section class="ax-ov-kpis">{tiles}</section>'
            f'<div id="ax-info" class="ax-card ax-info" role="status"></div>')

    # ---- card states ----
    rows = [("New", "new", cs["new"]), ("Learning", "learn", cs["learning"]), ("Young", "young", cs["young"]),
            ("Mature", "mature", cs["mature"]), ("Suspended", "susp", cs["suspended"])]
    if cs["buried"]:
        rows.append(("Buried", "susp", cs["buried"]))
    total = sum(v for _, _, v in rows) or 1
    bar = "".join(f'<i class="{k}" style="flex:{v}" title="{n}: {v}"></i>' for n, k, v in rows if v)
    lst = "".join(f'<div class="ax-state"><span class="ax-sw {k}"></span><span>{n}</span><b>{v}</b>'
                  f'<em>{round(100 * v / total)}%</em></div>' for n, k, v in rows)
    states = (f'<section class="ax-card ax-panel"><h2>Card states</h2><div class="ax-stack">{bar}</div>'
              f'<div class="ax-states">{lst}</div></section>')

    # ---- activity ----
    today = datetime.date.today()
    labels = [ui.WEEKDAY[(today - datetime.timedelta(days=13 - i)).weekday()] for i in range(14)]
    week, prev = sum(hist[-7:]), sum(hist[:7])
    trend = ""
    if prev:
        delta = round(100 * (week - prev) / prev)
        trend = (f'<span class="ax-chip {"up" if delta >= 0 else "down"}">{"▲" if delta >= 0 else "▼"} '
                 f'{abs(delta)}% vs. last week</span>')
    activity = (f'<section class="ax-card ax-panel"><div class="ax-panel-head"><h2>Activity</h2>{trend}</div>'
                f'<div class="ax-big">{week}<small> reviews this week</small></div>'
                + ui.columns(hist, labels, recent=7) + '</section>')

    space = "" if not due else """<script>document.addEventListener('keydown',function(e){
      if(['Space','Enter','NumpadEnter'].indexOf(e.code)<0||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
      if(e.target.closest&&e.target.closest('input,textarea,select,button,a,[data-info]'))return;
      e.preventDefault(); if(!e.repeat) pycmd('study');
    },true);</script>"""
    return (f'<main id="ax-overview">{hero}{kpis}<div class="ax-ov-grid">{states}{activity}</div></main>'
            + ui.INFO_JS + space)
