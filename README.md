# xinabox SMP Wiki

The pages are plain Markdown files in `docs/`. Item lists come from `data/`.

- **Change a page:** edit its file in `docs/`.
- **Add a page:** make a new `.md` file in `docs/` and add its name to `nav` in `wiki.json`.
- **Build it:** `python build.py`, then open `site/index.html`. Nothing needs installing.

- **Add an event:** in `docs/events.md`, copy an event and change its `{{event:first day:last day}}` line, like `{{event:2026-12-01:2026-12-31}}`. The timeline and "Right now" update by themselves.

`{{fishing-tiers}}`, `{{gear:mining}}` and similar lines are filled in from `data/`.
