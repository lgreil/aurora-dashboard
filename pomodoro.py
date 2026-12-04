# -*- coding: utf-8 -*-
"""Lean Pomodoro timer living in Anki's top bar.

Click the pill to start or pause. Tools › Aurora has reset and length settings.
Focus blocks roll into a break automatically; after the break it stops.
"""

from aqt import mw
from aqt.qt import QTimer, QApplication
from aqt.utils import tooltip, getText

_ID = "aurora-pomo"


class Pomodoro:
    def __init__(self, config_getter, config_setter):
        self._get_cfg = config_getter
        self._set_cfg = config_setter
        self.mode = "focus"
        self.running = False
        self.remaining = self._length("focus")
        self.timer = QTimer(mw)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)

    # ---- config ----
    def _length(self, mode):
        cfg = self._get_cfg()
        key = "pomodoro_focus_minutes" if mode == "focus" else "pomodoro_break_minutes"
        try:
            return max(1, int(cfg.get(key, 25 if mode == "focus" else 5))) * 60
        except (TypeError, ValueError):
            return (25 if mode == "focus" else 5) * 60

    # ---- state ----
    def toggle(self):
        self.running = not self.running
        if self.running:
            self.timer.start()
        else:
            self.timer.stop()
        self._refresh()

    def reset(self):
        self.timer.stop()
        self.running = False
        self.mode = "focus"
        self.remaining = self._length("focus")
        self._refresh()

    def set_lengths(self):
        cfg = self._get_cfg()
        text, ok = getText("Focus and break minutes, e.g. 25/5:", parent=mw,
                           default=f"{cfg.get('pomodoro_focus_minutes', 25)}/{cfg.get('pomodoro_break_minutes', 5)}")
        if not ok:
            return
        try:
            focus, brk = (int(x) for x in text.replace(" ", "").split("/"))
            assert focus > 0 and brk > 0
        except Exception:
            tooltip("Please enter two numbers like 25/5.")
            return
        cfg["pomodoro_focus_minutes"], cfg["pomodoro_break_minutes"] = focus, brk
        self._set_cfg(cfg)
        if not self.running:
            self.remaining = self._length(self.mode)
            self._refresh()

    def _tick(self):
        self.remaining -= 1
        if self.remaining <= 0:
            QApplication.beep()
            if self.mode == "focus":
                self.mode = "break"
                self.remaining = self._length("break")
                tooltip(f"Focus block done. Take a {self._length('break') // 60} min break.", period=5000)
            else:
                self.timer.stop()
                self.running = False
                self.mode = "focus"
                self.remaining = self._length("focus")
                tooltip("Break over. Ready for the next focus block?", period=5000)
        self._refresh()

    # ---- display ----
    def label(self):
        m, s = divmod(max(0, self.remaining), 60)
        return f"{m:02d}:{s:02d}"

    def classes(self):
        return " ".join(c for c in ("ax-pomo", self.mode, "running" if self.running else "") if c)

    def link_html(self):
        state = "Pause" if self.running else "Start"
        return (f'<a class="hitem {self.classes()}" id="{_ID}" href="#" title="{state} Pomodoro ({self.mode})" '
                f'onclick="return pycmd(\'aurora:pomo\')"><span class="ax-pomo-dot"></span>'
                f'<span class="ax-pomo-time">{self.label()}</span></a>')

    def _refresh(self):
        try:
            mw.toolbar.web.eval(
                f"(function(){{var a=document.getElementById('{_ID}');if(!a)return;"
                f"a.className='hitem {self.classes()}';"
                f"a.querySelector('.ax-pomo-time').textContent='{self.label()}';"
                f"a.title='{'Pause' if self.running else 'Start'} Pomodoro ({self.mode})';}})();")
        except Exception:
            pass
