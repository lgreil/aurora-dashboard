# -*- coding: utf-8 -*-
"""Decks screen: greeting header, KPI tiles, deck list and a side column."""

import datetime
import html

from . import stats, ui


def _greeting(hour):
    if hour < 5:
        return "Good night"
    if hour < 12:
        return "Good morning"
    if hour < 18:
        return "Good afternoon"
    return "Good evening"


def _deck_to_continue(col):
    """(deck id, name) to continue: the current deck if it has cards due, else the first top-level deck that does."""
    def has_due(node):
        return node.new_count + node.learn_count + node.review_count > 0

    try:
        tops = list(col.sched.deck_due_tree().children)
    except Exception:
        return None
    cur_id = col.decks.current()["id"]
    stack = list(tops)
    while stack:
        node = stack.pop()
        if node.deck_id == cur_id:
            if has_due(node):
                return node.deck_id, col.decks.name(node.deck_id)
            break
        stack.extend(node.children)
    for node in tops:
        if has_due(node):
            return node.deck_id, col.decks.name(node.deck_id)
    return None


def render(col):
    now = datetime.datetime.now()
    new, learn, review = stats.due_counts(col)
    due = new + learn + review
    done, secs = stats.today_studied(col)
    tm = stats.time_model(col)
    eta = stats.estimate_seconds(tm, new, learn, review)
    streak, active_today = stats.streak(col)
    ret, _ = stats.retention(col, 7)
    ahead = stats.forecast(col, 7)
    month = stats.daily_reviews(col, 30)

    # ---- hero ----
    pct = round(100 * done / (done + due)) if (done + due) else 100
    if due:
        headline = f"{due} cards due today <span class='ax-dot'>·</span> about {stats.minutes(eta)}"
    elif done:
        headline = "All done for today. Nice work."
    else:
        headline = "Nothing due today."
    cta = ""
    target = _deck_to_continue(col) if due else None
    if target:
        did, name = target
        name = html.escape(name.split("::")[-1])
        cur = {"id": did}
        cta = (f'<button class="ax-cta" onclick="return pycmd(\'open:{int(cur["id"])}\')">'
               f'{ui.icon("play", "ax-cta-ico")}Continue {name}<kbd>Space</kbd><kbd>↵</kbd></button>'
               f"""<script>document.addEventListener('keydown',function(e){{
      if(['Space','Enter','NumpadEnter'].indexOf(e.code)<0||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
      if(e.target.closest&&e.target.closest('input,textarea,select,button,a,[data-info]'))return;
      e.preventDefault(); if(!e.repeat) pycmd('open:{int(cur["id"])}');
    }},true);</script>""")
    date = f"{ui.DAYS[now.weekday()]}, {ui.MONTHS[now.month - 1]} {now.day}"
    ring = ui.ring([(done, "url(#ax-grad)"), (due, "transparent")], f"{pct}%", "today",
                   "Studied today vs. still due")
    ring = ring.replace('<svg viewBox="0 0 120 120" aria-hidden="true">',
                        '<svg viewBox="0 0 120 120" aria-hidden="true"><defs><linearGradient id="ax-grad" x1="0" y1="0" '
                        'x2="1" y2="1"><stop offset="0" stop-color="var(--ax-accent)"/><stop offset="1" '
                        'stop-color="var(--ax-accent-2)"/></linearGradient></defs>')
    hero = (f'<section id="ax-hero" class="ax-card ax-hero"><div class="ax-hero-text"><div class="ax-kicker">{date}</div>'
            f'<h1>{_greeting(now.hour)}</h1><p>{headline}</p>{cta}</div>{ring}</section>')

    # ---- tiles ----
    seg = (f'<div class="ax-seg"><i class="n" style="flex:{new}"></i><i class="l" style="flex:{learn}"></i>'
           f'<i class="r" style="flex:{review}"></i>{"" if due else "<i class=e></i>"}</div>' + ui.legend(new, learn, review))
    week = month[-7:]
    peak = max(week) or 1
    bars = "".join(f'<i class="{"today" if i == 6 else ""}" style="height:{max(6, round(100 * c / peak))}%" '
                   f'title="{c} reviews"></i>' for i, c in enumerate(week))
    if streak and not active_today:
        streak_sub = "study today to keep it"
    else:
        streak_sub = "on track" if streak else "start today"
    per_review = stats.review_seconds(tm)
    pace = (f"{stats.secs_label(tm['t_review'])} per review, {stats.secs_label(tm['t_learn'])} per learning step, "
            f"about {tm['steps_new']:.1f} answers per new card and {round(100 * tm['again_rate'])}% Again on reviews")
    tiles = "".join([
        ui.tile("due", "due", "Due today", due, f"≈ {stats.minutes(eta)}" if due else "all clear", seg,
                tip=("Cards Anki will show you today across all decks, within your daily limits. "
                     "The time is estimated from your own last 30 days: "
                     f"{pace}. Each Again adds the relearning steps that usually follow.")),
        ui.tile("done", "done", "Studied", done, stats.minutes(secs) if done else "not started yet",
                f'<div class="ax-bars">{bars}</div>',
                tip="Answers you gave today and the time you spent. The bars show reviews per day over the last 7 days."),
        ui.tile("streak", "streak", "Streak", f"{streak}<small> d</small>", streak_sub,
                tip="Days in a row with at least one answered card. Today counts as soon as you answer one card."),
        ui.tile("ret", "ret", "Retention", f"{round(ret)}<small>%</small>" if ret is not None else "–", "reviews · 7 days",
                tip="Share of your review answers in the last 7 days that were not “Again”. Learning steps are not counted."),
        ui.tile("next", "next", "Tomorrow", ahead[0],
                f"reviews · ≈ {stats.minutes(ahead[0] * per_review)}" if ahead[0] else "nothing scheduled yet",
                tip=("Review cards already scheduled for tomorrow in Anki. This is the real schedule, not a guess. "
                     "Not included: new cards, short learning steps and cards you forget today. "
                     f"Daily limits can lower the number. Time: about {stats.secs_label(per_review)} per review card, "
                     "including the relearning after an Again (from your last 30 days).")),
    ])
    kpis = f'<section id="ax-kpis">{tiles}</section>'

    # ---- side column: 30-day activity + next 7 days ----
    today = datetime.date.today()
    studied_days = sum(1 for c in month if c)
    labels = [ui.WEEKDAY[(today - datetime.timedelta(days=29 - i)).weekday()] if i % 5 == 4 or i == 29 else ""
              for i in range(30)]
    act = (f'<section class="ax-card ax-panel"><div class="ax-panel-head"><h2>Last 30 days</h2>'
           f'<span class="ax-chip">{studied_days}/30 days</span></div>'
           f'<div class="ax-big">{round(sum(month) / 30)}<small> reviews / day</small></div>'
           + ui.columns(month, labels, recent=7) + '</section>')
    fl = [ui.WEEKDAY[(today + datetime.timedelta(days=i)).weekday()] for i in range(1, 8)]
    nxt = (f'<section class="ax-card ax-panel"><div class="ax-panel-head"><h2>Next 7 days</h2>'
           f'<span class="ax-chip">{sum(ahead)} reviews</span></div>'
           + ui.columns(ahead, fl, highlight_last=False, recent=7) + '</section>')
    side = f'<aside id="ax-side">{act}{nxt}</aside>'

    return hero + kpis + side + _BADGE_JS


_BADGE_JS = """<script>(function(){
  function run(){
    function hue(s){var h=0;for(var i=0;i<s.length;i++){h=(h*31+s.charCodeAt(i))%360;}return h;}
    document.querySelectorAll('tr.deck a.deck').forEach(function(a){
      if(a.previousElementSibling&&a.previousElementSibling.classList.contains('ax-badge'))return;
      var t=(a.textContent||'').trim();var b=document.createElement('span');
      b.className='ax-badge';b.textContent=t.charAt(0).toUpperCase();
      b.style.setProperty('--h',hue(t));a.parentNode.insertBefore(b,a);
    });
  }
  if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',run);}else{run();}
})();</script>"""
