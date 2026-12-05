# -*- coding: utf-8 -*-
"""Read-only statistics queries shared by the dashboards."""

DAY = 86400


def day_cutoff(col):
    return col.sched.day_cutoff


def daily_reviews(col, days, dids=None):
    """Review counts per day, oldest first, today last."""
    cutoff = day_cutoff(col)
    where, args = "", []
    if dids:
        where = f" and cid in (select id from cards where did in ({','.join('?' * len(dids))}))"
        args = list(dids)
    rows = col.db.all(
        "select cast((? - id / 1000) / 86400 as int) d, count() from revlog where id > ?" + where + " group by d",
        cutoff, (cutoff - days * DAY) * 1000, *args)
    per = {int(d): int(c) for d, c in rows}
    return [per.get(i, 0) for i in range(days - 1, -1, -1)]


def today_studied(col):
    cards, secs = col.db.first(
        "select count(), coalesce(sum(time), 0) / 1000.0 from revlog where id > ?",
        (day_cutoff(col) - DAY) * 1000)
    return int(cards or 0), float(secs or 0)


def avg_seconds(col):
    n, secs = col.db.first(
        "select count(), coalesce(sum(min(time, 60000)), 0) / 1000.0 from revlog where id > ?",
        (day_cutoff(col) - 7 * DAY) * 1000)
    return (secs / n) if n else 8.0


def streak(col):
    cutoff = day_cutoff(col)
    days = {int(d) for d in col.db.list(
        "select distinct cast((? - id / 1000) / 86400 as int) from revlog where id > ?",
        cutoff, (cutoff - 400 * DAY) * 1000)}
    start = 0 if 0 in days else 1
    n = 0
    while (start + n) in days:
        n += 1
    return n, 0 in days


def retention(col, days, dids=None, reviews_only=True):
    """(percent or None, number of answers)."""
    where, args = "", []
    if dids:
        where = f" and cid in (select id from cards where did in ({','.join('?' * len(dids))}))"
        args = list(dids)
    if reviews_only:
        where += " and type = 1"
    since = (day_cutoff(col) - days * DAY) * 1000 if days else 0
    total, good = col.db.first(
        "select count(), sum(case when ease > 1 then 1 else 0 end) from revlog where id > ? and ease > 0" + where,
        since, *args)
    total = int(total or 0)
    return (round(100 * (good or 0) / total, 1) if total else None), total


def forecast(col, days):
    today = col.sched.today
    rows = col.db.all(
        "select due, count() from cards where queue in (2, 3) and due between ? and ? group by due",
        today + 1, today + days)
    per = {int(d): int(c) for d, c in rows}
    return [per.get(today + i, 0) for i in range(1, days + 1)]


def due_tree(col):
    try:
        return col.sched.deck_due_tree()
    except Exception:
        return None


def due_counts(col, tree=None):
    new = learn = review = 0
    try:
        for child in (tree or col.sched.deck_due_tree()).children:
            new += child.new_count
            learn += child.learn_count
            review += child.review_count
    except Exception:
        pass
    return new, learn, review


def card_states(col, dids):
    ph = ",".join("?" * len(dids))
    row = col.db.first(
        f"select count(), sum(queue = 0), sum(queue in (1, 3, 4)),sum(queue = 2 and ivl < 21), "
        f"sum(queue = 2 and ivl >= 21), sum(queue = -1),sum(lapses >= 8), sum(queue in (-2, -3)) "
        f"from cards where did in ({ph})", *dids)
    total, new, learning, young, mature, suspended, hard, buried = [int(v or 0) for v in row]
    return dict(total=total, new=new, learning=learning, young=young, mature=mature,
                suspended=suspended, hard=hard, buried=buried)


def _per_day(col, did, kind):
    """Daily limit ('new' or 'rev') of a deck's options; filtered decks count as unlimited."""
    try:
        return int(col.decks.config_dict_for_deck_id(did)[kind]["perDay"])
    except Exception:
        return 1


def next_due(col, dids):
    """Days until more cards show up in these finished decks (0 = later today, None = nothing).

    Called when nothing is due now, so anything due today or earlier was held back
    by a daily limit and comes tomorrow; the same goes for new cards. Decks whose
    limit is 0 are paused and do not count.
    """
    ph = ",".join("?" * len(dids))
    today = col.sched.today
    found = []
    new_dids = col.db.list(f"select distinct did from cards where did in ({ph}) and queue = 0", *dids)
    if any(_per_day(col, d, "new") > 0 for d in new_dids):
        found.append(1)
    lrn = col.db.scalar(f"select min(due) from cards where did in ({ph}) and queue = 1", *dids)
    if lrn:  # intraday learning: unix timestamp
        found.append(0 if lrn < col.sched.day_cutoff else 1)
    for did, day in col.db.all(
            f"select did, min(due) from cards where did in ({ph}) and queue in (2, 3) group by did", *dids):
        if _per_day(col, did, "rev") > 0:
            found.append(max(1, int(day) - today))
    return min(found) if found else None


def minutes(secs):
    m = int(round(secs / 60))
    if m < 1:
        return "under a minute"
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d} min"


# ---------------------------------------------------------------------------
# Time model: per-type pace from your own review history (last 30 days)
# ---------------------------------------------------------------------------
DEFAULTS = dict(t_learn=8.0, t_review=8.0, t_relearn=8.0, steps_new=3.0, again_rate=0.10, relearn_per_lapse=1.5)


def time_model(col, days=30):
    """Learn your pace from the revlog. Falls back to defaults where data is thin.

    t_learn / t_review / t_relearn: seconds per answer by revlog type (capped at 60 s)
    steps_new:          answers a new card gets on the day it is first studied
    again_rate:         share of review answers that are "Again"
    relearn_per_lapse:  relearning answers that follow one lapse
    """
    since = (day_cutoff(col) - days * DAY) * 1000
    m = dict(DEFAULTS)
    m["samples"] = {}
    for typ, key in ((0, "t_learn"), (1, "t_review"), (2, "t_relearn")):
        n, secs = col.db.first(
            "select count(), coalesce(sum(min(time, 60000)), 0) / 1000.0 from revlog "
            "where id > ? and type = ? and ease > 0", since, typ)
        m["samples"][key] = int(n or 0)
        if n and n >= 20:
            m[key] = secs / n
    # Answers per new card on its first day (cards first seen in the window).
    row = col.db.first(
        "select count(), avg(c) from (select r.cid, count() c from revlog r "
        "join (select cid, min(id) first from revlog group by cid having min(id) > ?) f on f.cid = r.cid "
        "where r.id < f.first + 86400000 and r.ease > 0 group by r.cid)", since)
    m["samples"]["steps_new"] = int(row[0] or 0)
    if row[0] and row[0] >= 10 and row[1]:
        m["steps_new"] = float(row[1])
    total, again = col.db.first(
        "select count(), sum(ease = 1) from revlog where id > ? and type = 1 and ease > 0", since)
    m["samples"]["again_rate"] = int(total or 0)
    if total and total >= 30:
        m["again_rate"] = (again or 0) / total
    relearn = col.db.scalar("select count() from revlog where id > ? and type = 2 and ease > 0", since) or 0
    if again and again >= 10:
        m["relearn_per_lapse"] = relearn / again
    return m


def review_seconds(m):
    return m["t_review"] + m["again_rate"] * m["relearn_per_lapse"] * m["t_relearn"]


def estimate_seconds(m, new, learn, review):
    return (new * m["steps_new"] * m["t_learn"]
            + learn * max(1.0, m["steps_new"] / 2) * m["t_learn"]
            + review * review_seconds(m))


def secs_label(s):
    return f"{s:.0f} s" if s >= 10 else f"{s:.1f} s"
