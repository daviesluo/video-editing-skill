"""A headline sums up the voice; it never copies it (references/08-animation.md,
"A headline sums up").

Reads every KineticTitle `text="..."` in the episode's scene file
(studio/src/episodes/EpNN.tsx) and sets it beside every sentence
of the script (episode.json segments). A headline fails when it shares a
run of five or more words with a script segment other than the hook (the
first segment, whose question the opening headline shows by design) and
the call to action (the last, which the end card shows word for word).

    python pipeline/headlines.py episodes/<id>
"""
import json
import re
import sys
from pathlib import Path

import config

RUN = 5
TITLE = re.compile(r"<KineticTitle\b[^>]*?\btext=\"([^\"]+)\"", re.S)


def words(s):
    s = s.replace("’", "'").replace("‘", "'").lower()
    s = re.sub(r"[|*]", " ", s)
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?|\d+(?:[.,]\d+)*", s)


def longest_run(a, b):
    best = 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def scene_file(episode_dir):
    episode_dir = Path(episode_dir).resolve()
    ep = json.loads((episode_dir / "episode.json").read_text())
    comp = ep.get("composition") or f"Ep{int(ep['number']):02d}"
    return ep, config.STUDIO / "src" / "episodes" / f"{comp}.tsx"


def faults(episode_dir):
    ep, tsx = scene_file(episode_dir)
    if not tsx.exists():
        return None
    segs = ep["segments"]
    body = segs[1:-1] if len(segs) > 2 else []
    out = []
    for text in TITLE.findall(tsx.read_text()):
        hw = words(text)
        # The opening headline is the hook's question, the end card the call
        # to action: both are meant to match their own words.
        if any(longest_run(hw, words(s["text"])) >= RUN for s in (segs[0], segs[-1])):
            continue
        for s in body:
            n = longest_run(hw, words(s["text"]))
            if n >= RUN:
                out.append(f"\"{text}\" copies {n} words of {s['id']}: \"{s['text']}\"")
    return out


def main(episode_dir):
    out = faults(episode_dir)
    if out is None:
        print("no scene file")
        return 0
    for line in out:
        print("FAIL", line)
    print("headlines OK" if not out else f"{len(out)} headline(s) copy the voice")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
