# -*- coding: utf-8 -*-
"""Small HTML building blocks shared by both dashboards."""

ICONS = {
    "due": '<path d="M12 7v5l3 2"/><circle cx="12" cy="12" r="8.5"/>',
    "done": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "streak": '<path d="M12 3c1 3.5 5 5.5 5 10a5 5 0 0 1-10 0c0-2.2 1-3.8 2.3-5 .2 1.6 1 2.6 2.2 3C11 8.5 11 6 12 3z"/>',
    "ret": '<path d="M12 3a9 9 0 1 0 9 9"/><path d="M12 7a5 5 0 1 0 5 5"/><circle cx="12" cy="12" r="1.2"/>',
    "next": '<rect x="4" y="5.5" width="16" height="14" rx="3"/><path d="M4 10h16M9 3.5v4M15 3.5v4"/>',
    "hard": '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17.5v.01"/>',
    "mature": '<path d="M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.4 6.7 19.4l1.2-6L3.4 9.3l6-.7z"/>',
    "recall": '<circle cx="12" cy="12" r="8.5"/><path d="M8.5 14a4 4 0 0 0 7 0M9 9.5v.01M15 9.5v.01"/>',
    "play": '<path d="M8 5.5v13l10-6.5z" fill="currentColor"/>',
}

WEEKDAY = "MTWTFSS"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def icon(name, cls="ax-ico"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def tile(kind, ico, label, value, sub, extra="", info=None, tag="div", tip=None):
    attrs = ""
    if tip:
        from html import escape
        attrs += f' data-tip="{escape(tip)}"'
    if info:
        attrs += f' data-info="{info}" onclick="axInfo(this)" tabindex="0" role="button"'
    return (f'<{tag} class="ax-card ax-tile ax-{kind}"{attrs}><div class="ax-tile-head">{icon(ico)}<span>{label}</span></div>'
            f'<div class="ax-tile-value">{value}</div><div class="ax-tile-sub">{sub}</div>{extra}</{tag}>')


def ring(segments, center, caption, title=""):
    """segments: list of (value, css colour). Draws a gapped donut."""
    total = sum(v for v, _ in segments)
    track = '<circle cx="60" cy="60" r="50" class="ax-ring-track"/>'
    parts, offset = "", 0.0
    for value, colour in segments:
        share = 100 * value / total if total else 0
        if share:
            gap = 1.6 if share < 100 else 0
            parts += (f'<circle cx="60" cy="60" r="50" class="ax-ring-seg" stroke="{colour}" pathLength="100" '
                      f'stroke-dasharray="{max(share - gap, .6)} {100 - share + gap}" stroke-dashoffset="{-offset}" '
                      f'transform="rotate(-90 60 60)"/>')
        offset += share
    return (f'<div class="ax-ring" title="{title}"><svg viewBox="0 0 120 120" aria-hidden="true">{track}{parts}</svg>'
            f'<div class="ax-ring-label"><b>{center}</b><span>{caption}</span></div></div>')


def legend(new, learn, review):
    return (f'<div class="ax-legend"><span class="n">{new} new</span><span class="l">{learn} learn</span>'
            f'<span class="r">{review} review</span></div>')


def columns(values, labels, highlight_last=True, recent=0):
    peak = max(values) or 1
    out = ""
    for i, (v, lab) in enumerate(zip(values, labels)):
        cls = "today" if highlight_last and i == len(values) - 1 else ("recent" if i >= len(values) - recent else "")
        out += (f'<div class="ax-col {cls}" title="{v}"><i style="height:{max(3, round(100 * v / peak))}%"></i>'
                f'<span>{lab}</span></div>')
    return f'<div class="ax-cols">{out}</div>'


INFO_JS = """<script>
function axInfo(el){
  var p=document.getElementById('ax-info'); if(!p) return;
  var same=el.classList.contains('active');
  document.querySelectorAll('[data-info]').forEach(function(t){t.classList.remove('active');});
  if(same){p.classList.remove('visible');return;}
  el.classList.add('active'); p.innerHTML=el.getAttribute('data-info'); p.classList.add('visible');
}
document.addEventListener('keydown',function(e){
  if((e.key==='Enter'||e.key===' ')&&e.target.matches&&e.target.matches('[data-info]')){e.preventDefault();axInfo(e.target);}
});
</script>"""
