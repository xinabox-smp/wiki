# xinabox SMP Wiki

The pages are plain Markdown files in `docs/`. Item lists come from `data/`.

- **Change a page:** edit its file in `docs/`.
- **Add a page:** make a new `.md` file in `docs/` and add its name to `nav` in `wiki.json`.
- **Build it:** `python build.py look` builds it and opens it in your browser. Nothing needs installing.
- **Addresses:** `docs/fishing.md` is at `/fishing`, and `docs/player-eli69.md` is at `/player/eli69`. Link between pages with the file name, like `[Fishing](fishing.md)`.

- **Add an event:** in `docs/events.md`, copy an event and change its `{{event:first day:last day}}` line, like `{{event:2026-12-01:2026-12-31}}`. The timeline and "Right now" update by themselves.

`{{fishing-tiers}}`, `{{gear:mining}}` and similar lines are filled in from `data/`.

## Player pages

To add a player, make `docs/player-<name>.md` (small letters, and `-` instead of `_`) with these lines:

    # TheirName

    {{player:TheirName}}

    ## On the server

    - Something they did.

The skin, numbers, records and cosmetics fill in by themselves when the wiki publishes, and the player shows up on the Players page. Keep it friendly: no bans, accusations or real-life details.
