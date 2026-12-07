# Aurora Dashboard for Anki

[AnkiWeb](https://ankiweb.net/shared/info/359933796) · code `359933796`

A calm, Apple-style dashboard for Anki desktop. Light and dark mode.

- **Decks screen:** greeting, today ring, tiles for due / studied / streak / retention / tomorrow
  (hover a tile for an explanation), coloured deck badges, 30-day activity and 7-day forecast.
  **Space** or **Enter** continues a deck that has cards due.
- **Deck overview:** due ring with Start Study (**Space** or **Enter**), retention / hard / mature /
  recall tiles (click for details), card states and 14-day activity.
- **Finished deck:** instead of Anki's congratulations page you see the same dashboard, with when
  the next cards come, Custom Study and Unbury.
- **Pomodoro** in the top bar: click to start or pause. Tools › Aurora to reset or change lengths.

Time estimates are learned from your own review history (last 30 days): seconds per review and
learning step, answers per new card and your Again rate. Everything is computed locally from your
collection; nothing leaves your computer.

## Install

- From [AnkiWeb](https://ankiweb.net/shared/info/359933796): Tools › Add-ons › Get Add-ons, then enter the code **359933796**.
- From GitHub: download `aurora_dashboard.ankiaddon` from the
  [latest release](https://github.com/lgreil/aurora-dashboard/releases/latest) and double-click it,
  or use Tools › Add-ons › Install from file.

Tested with Anki 26.9. Meant for 25.09 and later.

## Settings

Tools › Add-ons › Aurora Dashboard › Config: Pomodoro focus and break minutes, and whether the timer
shows in the top bar.

## Build

```
git archive --format=zip -o aurora_dashboard.ankiaddon HEAD
```

## License

MIT
