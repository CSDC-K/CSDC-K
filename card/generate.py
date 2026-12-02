"""Builds Kuzey's terminal-style profile card (dark_mode.svg / light_mode.svg).

    python card/generate.py           # build with the repo count saved in card/stats.json
    python card/generate.py --stats   # fetch the current public repo count first (used by the workflow)

Edit HEADER / LEFT / RIGHT below to change what the card says. The text is laid out in two columns.
"""
import base64
import json
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARD = ROOT / "card"
USER = "CSDC-K"
KEYW = 11  # key column width (characters)

HEADER = [
    ("title", "Kuzey Ceylan"),
    ("subtitle", "systems & autonomous software developer"),
]

LEFT = [
    ("section", "about"),
    ("kv", "OS", "Arch Linux · CachyOS"),
    ("kv", "Host", "Vocational High School (AMP), Adana, TR"),
    ("kv", "Major", "Software Development · class of 2027"),
    ("kv", "Now", "IT intern @ Çukurova University Hospital"),
    ("kv", "Goal", "Software architect, backend systems"),
    ("kv", "Speaks", "Turkish · English"),
    ("gap",),
    ("section", "stack"),
    ("kv", "Languages", "Rust · Python · TypeScript · C#"),
    ("kv", "Frameworks", "Tauri · OpenCV · YOLOv8 · MediaPipe · Slint"),
    ("kv", "Hardware", "Raspberry Pi 5 · Hailo-8L · ESP32"),
    ("kv", "Tools", "Linux · Git · Roboflow"),
]

RIGHT = [
    ("section", "competitions"),
    ("rank", "1st", "gold", "Hack Club Horizons Arcana · Singapore '26"),
    ("rank", "2nd", "silver", "Mini Sumo · 17th MEB Robot Competition '25"),
    ("rank", "3rd", "bronze", "Mini Sumo & Maze · Kendin Yap, Kütahya '25"),
    ("rank", "TL", "tag", "Fast Line Follower · KodeLig, Kocaeli '26"),
    ("rank", "AUT", "tag", "Autonomous Car · 18th MEB Robot Comp. '26"),
    ("rank", "SCI", "tag", "TÜBİTAK 4006 Science Fair '25"),
    ("gap",),
    ("section", "projects"),
    ("text", "Defused · Autonomous-Vehicle · Trigox · Oryxis"),
    ("text", "Makereadme · M.E.D.A · TheSoundOfYourHardware"),
    ("gap",),
    ("contact",),
]

THEMES = {
    "dark": dict(bg="#0d1117", bar="#161b22", border="#30363d", text="#c9d1d9", dim="#6e7681",
                 key="#79c0ff", value="#e6edf3", section="#d2a8ff", title="#ffffff", prompt="#7ee787",
                 gold="#e3b341", silver="#b1bac4", bronze="#db8a4d", tag="#58a6ff"),
    "light": dict(bg="#ffffff", bar="#f6f8fa", border="#d0d7de", text="#24292f", dim="#8c959f",
                  key="#0550ae", value="#1f2328", section="#8250df", title="#000000", prompt="#1a7f37",
                  gold="#9a6700", silver="#57606a", bronze="#953800", tag="#0969da"),
}
PALETTE = ["#ff7b72", "#ffa657", "#e3b341", "#7ee787", "#79c0ff", "#d2a8ff", "#ff9bce", "#c9d1d9"]


def fetch_repos():
    req = urllib.request.Request(f"https://api.github.com/users/{USER}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-card"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req, timeout=30) as r:
        repos = json.load(r)["public_repos"]
    (CARD / "stats.json").write_text(json.dumps({"repos": repos}, indent=2) + "\n")
    return repos


def saved_repos():
    p = CARD / "stats.json"
    return json.loads(p.read_text())["repos"] if p.exists() else "-"


def span(color, s, extra=""):
    return f'<tspan fill="{color}"{extra}>{escape(s)}</tspan>'


def font_css():
    """Embed JetBrains Mono (subset, OFL licensed, see card/fonts/OFL.txt) so the card looks
    the same everywhere: an SVG shown as an image can't load fonts from outside."""
    css = ""
    for weight, name in ((400, "Regular"), (700, "Bold")):
        f = CARD / "fonts" / f"JetBrainsMono-{name}.subset.woff2"
        if f.exists():
            b64 = base64.b64encode(f.read_bytes()).decode()
            css += (f"@font-face{{font-family:'JBM';font-weight:{weight};"
                    f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return css


def line(t, item, repos):
    kind = item[0]
    if kind == "title":
        return span(t["title"], item[1], ' font-weight="bold" font-size="18px"')
    if kind == "subtitle":
        return span(t["dim"], item[1])
    if kind == "section":
        return span(t["section"], f"── {item[1]} ") + span(t["border"], "─" * (52 - len(item[1])))
    if kind == "kv":
        return span(t["key"], item[1].ljust(KEYW)) + span(t["value"], item[2])
    if kind == "rank":
        return span(t[item[2]], f"[{item[1]:^3}]", ' font-weight="bold"') + " " + span(t["value"], item[3])
    if kind == "text":
        return span(t["value"], item[1])
    if kind == "contact":
        return (span(t["key"], "Web ") + span(t["value"], "kuzey.dev") + span(t["dim"], "   ·   ") +
                span(t["key"], "GitHub ") + span(t["value"], USER) + span(t["dim"], "   ·   ") +
                span(t["key"], "Repos ") + span(t["value"], str(repos)))
    return None


def column(t, items, x, y0, lh, repos):
    out = [f'<text x="{x}" y="{y0}" font-size="13px" fill="{t["text"]}">']
    for i, item in enumerate(items):
        s = line(t, item, repos)
        if s:
            out.append(f'<tspan x="{x}" y="{y0 + i * lh}">{s}</tspan>')
    out.append("</text>")
    return out


def build(theme, repos):
    t = THEMES[theme]
    W, bar, lh = 980, 34, 17
    lx, rx = 20, 500                      # left / right column x
    hy = bar + 62                         # header (name) baseline
    cy = hy + (len(HEADER) + 1) * lh      # first line of the columns
    rows = max(len(LEFT), len(RIGHT))
    H = cy + rows * lh + 48

    o = ["<?xml version='1.0' encoding='UTF-8'?>",
         f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="\'JBM\',\'JetBrains Mono\',Consolas,\'DejaVu Sans Mono\',monospace">',
         "<style>" + font_css() + "text,tspan{white-space:pre}"
         "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:blink 1.1s steps(1) infinite}</style>",
         f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>',
         f'<path d="M0.5 12.5 a12 12 0 0 1 12 -12 h{W-25} a12 12 0 0 1 12 12 v{bar-12} h-{W-1} z" fill="{t["bar"]}" stroke="{t["border"]}"/>']
    for k, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        o.append(f'<circle cx="{22 + k * 20}" cy="{bar/2+0.5}" r="6" fill="{c}"/>')
    o.append(f'<text x="{W/2}" y="{bar/2+5}" text-anchor="middle" font-size="13px" fill="{t["dim"]}">kuzey@CSDC-K: ~</text>')

    # prompt line
    py = bar + 26
    o.append(f'<text x="20" y="{py}" font-size="13px">{span(t["prompt"], "kuzey@CSDC-K")}{span(t["text"], ":")}'
             f'{span(t["key"], "~")}{span(t["text"], "$ kfetch --user kuzey")}</text>')

    o += column(t, HEADER, lx, hy, lh, repos)
    o += column(t, LEFT, lx, cy, lh, repos)
    o += column(t, RIGHT, rx, cy, lh, repos)

    # blinking prompt + colour palette at the bottom
    by = H - 22
    o.append(f'<text x="20" y="{by}" font-size="13px">{span(t["prompt"], "kuzey@CSDC-K")}{span(t["text"], ":")}'
             f'{span(t["key"], "~")}{span(t["text"], "$ ")}</text>')
    o.append(f'<rect class="cur" x="{20 + 16 * 7.8:.0f}" y="{by - 12}" width="8" height="15" fill="{t["text"]}"/>')
    for k, c in enumerate(PALETTE):
        o.append(f'<rect x="{rx + k * 26}" y="{by - 12}" width="22" height="14" rx="2" fill="{c}"/>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main():
    repos = fetch_repos() if "--stats" in sys.argv else saved_repos()
    for theme in THEMES:
        (ROOT / f"{theme}_mode.svg").write_text(build(theme, repos), encoding="utf-8")
    print("built, repos =", repos)


if __name__ == "__main__":
    main()
