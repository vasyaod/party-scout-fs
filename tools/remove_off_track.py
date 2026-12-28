#!/usr/bin/env python3
"""Take spectator games off the `sports` track (REQUIREMENTS.md rules 3d-i and 7).

Rule 7 lets a published card out of a week file when rule 3d-i keeps it off the
`sports` track: a game people only watch. Which cards those are is decided by a
person or a reviewed list; this makes the edit and keeps the tree consistent:

  - the card leaves `data/<city>/<week>.json`, `sports` track only;
  - the counts in `data/<city>/index.json` and `data/stats.json` follow. The
    quality numbers in stats.json are the service's, rebuilt whole by its next
    flush that writes a card;
  - the card's prerendered page is deleted, or it would keep answering for a card
    that is gone. The week page and sitemap follow with the service's next flush.

It prints the `Off-track:` trailers for the commit message on stdout, everything
else on stderr. A card already gone is reported and skipped, so a list can be
applied again on a newer `main`. A card on another track, or an eid that matches
two cards, stops the run before anything is written.

Usage:
    tools/remove_off_track.py [--root <dir>] <city>/<week>/<eid> ...
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK = "sports"
REASON = "spectator-game"
CARD = re.compile(r"^([a-z0-9][a-z0-9-]*)/(\d{4}-\d{2}-\d{2})/([a-z0-9][a-z0-9-]*)$")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, payload):
    """The shape the service writes: two-space indent, no trailing newline."""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, indent=2))


def take_out(week, eid, where):
    """Remove the `sports` card `eid` from `week` and return it, None if absent."""
    hits = [
        (track, card)
        for track, cards in week["tracks"].items()
        for card in cards
        if card.get("eid") == eid
    ]
    if not hits:
        return None
    if len(hits) > 1:
        sys.exit(f"error: {where} matches {len(hits)} cards; nothing written")
    track, card = hits[0]
    if track != TRACK:
        sys.exit(f"error: {where} is on `{track}`, not `{TRACK}`; nothing written")
    week["tracks"][track].remove(card)
    return card


def lower(entry):
    """One card fewer in a stats.json roll-up."""
    entry["n"] -= 1
    if isinstance(entry.get("summary"), dict):
        entry["summary"]["n"] -= 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=ROOT, help="repository root")
    parser.add_argument("cards", nargs="+", metavar="<city>/<week>/<eid>")
    args = parser.parse_args()

    data = os.path.join(args.root, "data")
    weeks, removed = {}, []
    for where in dict.fromkeys(args.cards):
        match = CARD.match(where)
        if not match:
            sys.exit(f"error: {where!r} is not <city>/<week>/<eid>; nothing written")
        city, monday, eid = match.groups()
        if (city, monday) not in weeks:
            path = os.path.join(data, city, f"{monday}.json")
            if not os.path.exists(path):
                sys.exit(f"error: no week file for {where}; nothing written")
            weeks[city, monday] = load(path)
        card = take_out(weeks[city, monday], eid, where)
        if card is None:
            print(f"already gone: {where}", file=sys.stderr)
        else:
            removed.append((city, monday, eid, card))
    if not removed:
        print("nothing to remove", file=sys.stderr)
        return 0

    stats = load(os.path.join(data, "stats.json"))
    indexes = {city: load(os.path.join(data, city, "index.json")) for city, *_ in removed}
    for city, monday, _, card in removed:
        for entry in indexes[city]["weeks"]:
            if entry["week_start"] == monday:
                entry["counts"][TRACK] -= 1
        lower(stats["total"])
        for town in stats["cities"]:
            if town["city"] != city:
                continue
            lower(town)
            for entry in town["weeks"]:
                if entry["week_start"] != monday:
                    continue
                lower(entry)
                for day in entry.get("days", []):
                    if day["date"] == card.get("date"):
                        lower(day)

    for city, monday in sorted({(city, monday) for city, monday, *_ in removed}):
        save(os.path.join(data, city, f"{monday}.json"), weeks[city, monday])
    for city, index in indexes.items():
        save(os.path.join(data, city, "index.json"), index)
    save(os.path.join(data, "stats.json"), stats)
    for city, monday, eid, card in removed:
        page = os.path.join(args.root, city, monday, eid, "index.html")
        if os.path.exists(page):
            os.remove(page)
            os.rmdir(os.path.dirname(page))
        print(f"removed: {city}/{monday}/{eid}  {card.get('name')}", file=sys.stderr)
        print(f"Off-track: {card['id']} ({REASON})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
