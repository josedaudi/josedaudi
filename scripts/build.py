#!/usr/bin/env python3
"""Build the profile README and its SVG panels.

All text is set in Nunito and converted to vector outlines, so the panels look
the same everywhere without loading a web font (GitHub strips CSS and fonts from
READMEs, and SVGs shown as images cannot fetch fonts).

Edit the CONTENT section below, then run:

    pip install fonttools uharfbuzz
    python3 scripts/build.py

This rewrites assets/light/*.svg, assets/dark/*.svg and README.md.
"""
from __future__ import annotations

import html
import math
import random
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT_PATH = ROOT / "fonts" / "Nunito-Variable.ttf"

# --------------------------------------------------------------------------
# CONTENT
# --------------------------------------------------------------------------

NAME = "Joseph Daudi"
EYEBROW = "FOUNDER & CEO  ·  ENCIPHER COMPANY LTD"
TAGLINE = ("I engineer the systems operations run on: AI, data pipelines, "
           "automation and integration, built to keep running long after the pilot.")
LOCATION = "DAR ES SALAAM, TANZANIA"

LINKS = [
    # (file, label, url, primary)
    ("btn-encipher", "Work with Encipher", "https://www.encipher.co.tz", True),
    ("btn-linkedin", "LinkedIn", "https://www.linkedin.com/in/joseph-daudi/", False),
    ("btn-email", "support@encipher.co.tz", "mailto:support@encipher.co.tz", False),
]

SECTIONS = {
    "build": ("01", "What we build at Encipher",
              "Good software too often stops at the pilot. I started Encipher "
              "Company Ltd to close that gap: operations software, AI and "
              "integration platforms that African institutions can depend on "
              "and run themselves."),
    "do": ("02", "What I do", None),
    "tools": ("03", "Toolkit", None),
}

PLATFORMS = [
    ("petrolink", "PetroLink", "FUEL STATION INTELLIGENCE",
     "Know every litre, the same day, across every station.",
     "One daily record of stock, sales and cash, so a loss is caught while it "
     "can still be explained.",
     "https://www.encipher.co.tz/platforms/petrolink"),
    ("prism", "PRISM", "BANKING OPERATIONS INTELLIGENCE",
     "Onboarding, lending and approvals that move in minutes and stand up to audit.",
     "Workflow automation, AI/ML, AML checks and computer vision for banks, "
     "microfinance, SACCOs and insurers.",
     "https://www.encipher.co.tz/platforms/prism"),
    ("die", "Documents Intelligence Engine", "DOCUMENT PROCESSING",
     "Paper in, checked data out, with no re-keying.",
     "Reads invoices, statements and claims, checks what it finds and passes "
     "clean data to core systems.",
     "https://www.encipher.co.tz/platforms/documents-intelligence-engine"),
    ("esync", "e-sync", "FLEET INTELLIGENCE",
     "One live view of your whole fleet, whatever trackers you run.",
     "Vehicle tracking, utilisation and driver insight across tracking "
     "hardware from several suppliers.",
     "https://www.encipher.co.tz/platforms/e-sync"),
]

# **text** is set in bold.
CAPABILITIES = [
    ("AI & machine learning",
     "Applied AI that does real work inside operations. In **PRISM**, AI/ML, "
     "computer vision and anti-money-laundering checks run inside the "
     "onboarding, lending and approval workflows of financial institutions. In "
     "the **Documents Intelligence Engine**, they read invoices, statements and "
     "claims and pass validated data to core systems."),
    ("Intelligent automation",
     "Taking the re-keying, chasing and manual approvals out of document- and "
     "approval-heavy workflows, as **PRISM** does for onboarding, lending and "
     "approvals."),
    ("Data pipelines",
     "Event-driven pipelines on **Apache Kafka**, built for safe offset "
     "commits, per-key ordering, rate limiting and retries, moving data "
     "reliably between core systems."),
    ("Banking & enterprise integration",
     "Repeated **WSO2** and **ISO 8583** integration work for **CRDB Bank PLC** "
     "through Chakray, and first-line production support during a core "
     "banking system (CBS) migration."),
    ("Backend, APIs & deployment",
     "Python (Django, DRF, FastAPI), Node.js and GraphQL. Dockerised services "
     "and Ansible-automated deploys on AWS."),
]

TOOLS = [
    ("LANGUAGES & BACKEND",
     ["Python", "Django", "DRF", "FastAPI", "Java", "Kotlin", "Node.js", "GraphQL"]),
    ("AI & DATA",
     ["Computer Vision", "Document AI", "AML", "Apache Kafka", "PostgreSQL", "Redis"]),
    ("INTEGRATION & INFRA",
     ["WSO2", "ISO 8583", "Docker", "Ansible", "AWS"]),
]

CTA_TITLE = "Have a system your operation can't afford to lose?"
CTA_BODY = ("Open to client projects in banking, fuel, fleet and document-heavy "
            "operations, and to partnerships and engineering talent across East Africa.")
CTA_ACTION = "Start a conversation at encipher.co.tz"
CTA_URL = "https://www.encipher.co.tz"

# --------------------------------------------------------------------------
# THEMES
# --------------------------------------------------------------------------

THEMES = {
    "dark": dict(
        bg="#0B1018", panel="#0F1621", panel2="#131C29", line="#1E2A3A",
        text="#EEF2F7", soft="#C3CCD8", muted="#8592A3",
        accent="#3DD6C1", accent2="#5AA9FF", on_accent="#04130F",
        dot="#22303F",
    ),
    "light": dict(
        bg="#FFFFFF", panel="#F7F9FB", panel2="#FFFFFF", line="#E3E8EF",
        text="#0D1623", soft="#334155", muted="#5B6778",
        accent="#0E8C7E", accent2="#2563EB", on_accent="#FFFFFF",
        dot="#D9E0E8",
    ),
}

W = 1000  # every panel is 1000 units wide and scales to the README column

# --------------------------------------------------------------------------
# TYPE ENGINE: shape with HarfBuzz, draw glyph outlines as SVG paths
# --------------------------------------------------------------------------


class Type:
    def __init__(self, path: Path):
        self.tt = TTFont(path)
        self.upem = self.tt["head"].unitsPerEm
        self.face = hb.Face(hb.Blob.from_file_path(str(path)))
        self._fonts: dict[int, hb.Font] = {}
        self._sets: dict[int, object] = {}

    def _hb(self, wght):
        if wght not in self._fonts:
            f = hb.Font(self.face)
            f.set_variations({"wght": wght})
            self._fonts[wght] = f
        return self._fonts[wght]

    def _gs(self, wght):
        if wght not in self._sets:
            self._sets[wght] = self.tt.getGlyphSet(location={"wght": wght})
        return self._sets[wght]

    def _shape(self, text, wght):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self._hb(wght), buf, {"kern": True, "liga": True})
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text, size, wght=400, track=0.0):
        infos, pos = self._shape(text, wght)
        s = size / self.upem
        return sum(p.x_advance for p in pos) * s + track * size * len(infos)

    def run(self, text, x, y, size, wght=400, track=0.0):
        """Glyphs of one text run as <use> references to shared glyph outlines."""
        infos, pos = self._shape(text, wght)
        s = size / self.upem
        uses, cx = [], 0.0
        for info, p in zip(infos, pos):
            name = self.tt.getGlyphName(info.codepoint)
            gid = f"g{wght}-{info.codepoint}"
            if gid not in GLYPHS:
                pen = SVGPathPen(self._gs(wght), ntos=lambda v: str(round(v)))
                self._gs(wght)[name].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
                GLYPHS[gid] = pen.getCommands()
            if GLYPHS[gid]:
                gx = cx + p.x_offset
                uses.append(f'<use href="#{gid}" x="{gx:.0f}"/>' if gx else f'<use href="#{gid}"/>')
            cx += p.x_advance + track * self.upem
        return f'transform="translate({x:.2f} {y:.2f}) scale({s:.5f})"', "".join(uses)

    def wrap(self, text, size, wght, maxw):
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = f"{cur} {w}".strip()
            if cur and self.width(t, size, wght) > maxw:
                lines.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            lines.append(cur)
        return lines


GLYPHS: dict[str, str] = {}  # glyph outlines used by the panel being built
T = Type(FONT_PATH)


def txt(text, x, y, size, wght, fill, track=0.0, anchor="start", opacity=None):
    if anchor != "start":
        w = T.width(text, size, wght, track)
        x = x - (w if anchor == "end" else w / 2)
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    tr, uses = T.run(text, x, y, size, wght, track)
    return f'<g fill="{fill}"{op} {tr}>{uses}</g>'


def para(text, x, y, size, wght, fill, maxw, lh):
    lines = T.wrap(text, size, wght, maxw)
    out = [txt(line, x, y + i * lh, size, wght, fill) for i, line in enumerate(lines)]
    return "".join(out), len(lines)


def rich_para(text, x, y, size, maxw, lh, reg, bold, wreg=500, wbold=800):
    """Paragraph where **segments** are bold and brighter."""
    tokens = []  # (word, bold, glued to previous word)
    parts = re.split(r"\*\*", text)
    for i, part in enumerate(parts):
        for k, word in enumerate(part.split()):
            glue = (k == 0 and bool(tokens) and not part[:1].isspace()
                    and not parts[i - 1][-1:].isspace())
            tokens.append((word, i % 2 == 1, glue))
    space = T.width(" ", size, wreg)
    lines, cur, curw = [], [], 0.0
    for word, b, glue in tokens:
        ww = T.width(word, size, wbold if b else wreg)
        add = ww if not cur else (0 if glue else space) + ww
        if cur and curw + add > maxw and not glue:
            lines.append(cur)
            cur, curw = [(word, b, ww, False)], ww
        else:
            cur.append((word, b, ww, glue))
            curw += add
    if cur:
        lines.append(cur)
    out = []
    for li, line in enumerate(lines):
        cx = x
        for k, (word, b, ww, glue) in enumerate(line):
            if k and not glue:
                cx += space
            out.append(txt(word, cx, y + li * lh, size, wbold if b else wreg,
                           bold if b else reg))
            cx += ww
    return "".join(out), len(lines)


def arrow(x, y, color, size=14, sw=2.2):
    """Custom drawn arrow: a stroke and a chevron. x,y is the left of the shaft."""
    h = size * 0.38
    return (f'<g fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round"><path d="M{x:.1f} {y:.1f}H{x + size:.1f}"/>'
            f'<path d="M{x + size - h:.1f} {y - h:.1f}L{x + size:.1f} {y:.1f}'
            f'L{x + size - h:.1f} {y + h:.1f}"/></g>')


def svg(w, h, body, title):
    defs = "".join(f'<path id="{k}" d="{v}"/>' for k, v in sorted(GLYPHS.items()) if v)
    GLYPHS.clear()
    body = f"<defs>{defs}</defs>{body}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}">'
            f'<title>{html.escape(title)}</title>{body}</svg>\n')


# --------------------------------------------------------------------------
# PANELS
# --------------------------------------------------------------------------


def header(c):
    H = 400
    pad = 64
    rng = random.Random(7)
    # abstract network on the right: an integration motif drawn from nodes and links
    nodes = []
    while len(nodes) < 15:
        p = (rng.uniform(660, 950), rng.uniform(56, H - 56))
        if all(math.dist(p, q) > 58 for q in nodes):
            nodes.append(p)
    edges = set()
    for i, p in enumerate(nodes):
        near = sorted(range(len(nodes)), key=lambda j: math.dist(p, nodes[j]))[1:3]
        for j in near:
            edges.add(tuple(sorted((i, j))))
    net = [f'<path d="M{nodes[i][0]:.1f} {nodes[i][1]:.1f}L{nodes[j][0]:.1f} {nodes[j][1]:.1f}" '
           f'stroke="{c["line"]}" stroke-width="1.4"/>' for i, j in sorted(edges)]
    hot = {2, 7, 11}
    for k, (x, y) in enumerate(nodes):
        if k in hot:
            d = 1.2 + k * 0.35
            net.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{c["accent"]}" '
                f'stroke-width="1.5"><animate attributeName="r" values="5;16;5" dur="{d + 3:.1f}s" '
                f'repeatCount="indefinite"/><animate attributeName="stroke-opacity" '
                f'values="0.8;0;0.8" dur="{d + 3:.1f}s" repeatCount="indefinite"/></circle>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{c["accent"]}"/>')
        else:
            net.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{c["panel"]}" '
                       f'stroke="{c["muted"]}" stroke-width="1.4"/>')

    body = [
        '<defs>'
        f'<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{c["accent"]}"/>'
        f'<stop offset="1" stop-color="{c["accent2"]}"/></linearGradient>'
        f'<radialGradient id="fade" cx="0.82" cy="0.5" r="0.55">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="1"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.3" fill="{c["dot"]}"/></pattern>'
        f'<clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
        '</defs>',
        f'<g clip-path="url(#clip)">',
        f'<rect width="{W}" height="{H}" fill="{c["panel"]}"/>',
        f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#m)"/>',
        f'<g>{"".join(net)}</g>',
        f'<rect width="{W}" height="4" fill="url(#bar)"/>',
        '</g>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="21.5" fill="none" '
        f'stroke="{c["line"]}"/>',
        txt(EYEBROW, pad, 104, 14, 850, c["accent"], track=0.16),
        txt(NAME, pad - 3, 188, 78, 900, c["text"], track=-0.012),
        f'<rect x="{pad}" y="214" width="72" height="5" rx="2.5" fill="url(#bar)">'
        f'<animate attributeName="width" values="72;132;72" dur="6s" repeatCount="indefinite" '
        f'calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/></rect>',
    ]
    p, n = para(TAGLINE, pad, 268, 22, 600, c["soft"], 560, 33)
    body.append(p)
    body.append(txt(LOCATION, pad, 268 + n * 33 + 18, 13, 800, c["muted"], track=0.16))
    title = f"{NAME}. {EYEBROW.replace('  ', ' ')}. {TAGLINE} {LOCATION.title()}."
    return svg(W, H, "".join(body), title)


def button(c, label, primary):
    H, size, wght = 52, 17, 800
    tw = T.width(label, size, wght)
    w = math.ceil(tw + 36 + 30 + 18)
    fill = c["accent"] if primary else c["panel"]
    ink = c["on_accent"] if primary else c["text"]
    stroke = c["accent"] if primary else c["line"]
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{H - 2}" rx="{(H - 2) / 2}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
            + txt(label, 30, 32.5, size, wght, ink)
            + arrow(30 + tw + 12, 26, c["on_accent"] if primary else c["accent"], 13, 2.2))
    return svg(w, H, body, label), w, H


def section(c, num, title, lead):
    size = 36
    y0 = 62
    body = [txt(num, 0, y0 - 22, 14, 900, c["accent"], track=0.14)]
    body.append(txt(title, 0, y0 + 26, size, 900, c["text"], track=-0.01))
    tw = T.width(title, size, 900, -0.01)
    body.append(f'<rect x="{tw + 28:.1f}" y="{y0 + 13}" width="{W - tw - 28:.1f}" height="1.5" '
                f'fill="{c["line"]}"/>')
    H = y0 + 52
    if lead:
        p, n = para(lead, 0, H + 22, 19, 500, c["soft"], 860, 30)
        body.append(p)
        H += 22 + (n - 1) * 30 + 22
    full = f"{num}. {title}." + (f" {lead}" if lead else "")
    return svg(W, H, "".join(body), full)


def platform_cards(c):
    CW, pad = 490, 34
    blocks = []
    for slug, name, cat, tag, desc, url in PLATFORMS:
        tag_lines = T.wrap(tag, 19, 750, CW - 2 * pad)
        desc_lines = T.wrap(desc, 15.5, 500, CW - 2 * pad)
        blocks.append((tag_lines, desc_lines))
    max_tag = max(len(b[0]) for b in blocks)
    max_desc = max(len(b[1]) for b in blocks)
    CH = 120 + max_tag * 27 + 16 + max_desc * 24 + 62
    out = {}
    for i, ((slug, name, cat, tag, desc, url), (tl, dl)) in enumerate(zip(PLATFORMS, blocks)):
        b = [
            f'<defs><linearGradient id="g{slug}" x1="0" x2="1"><stop offset="0" '
            f'stop-color="{c["accent"]}"/><stop offset="1" stop-color="{c["accent2"]}"/>'
            f'</linearGradient><clipPath id="c{slug}"><rect width="{CW}" height="{CH}" '
            f'rx="18"/></clipPath></defs>',
            f'<g clip-path="url(#c{slug})"><rect width="{CW}" height="{CH}" fill="{c["panel"]}"/>'
            f'<rect width="4" height="{CH}" fill="url(#g{slug})"/></g>',
            f'<rect x="0.5" y="0.5" width="{CW - 1}" height="{CH - 1}" rx="17.5" fill="none" '
            f'stroke="{c["line"]}"/>',
            txt(f"{i + 1:02d}", CW - pad, 50, 13, 900, c["muted"], track=0.12, anchor="end"),
            txt(cat, pad, 50, 12.5, 850, c["accent"], track=0.15),
            txt(name, pad, 92, min(30, 30 * (CW - 2 * pad - 8) / T.width(name, 30, 900, -0.01)),
                900, c["text"], track=-0.01),
        ]
        y = 92 + 40
        for line in tl:
            b.append(txt(line, pad, y, 19, 750, c["text"]))
            y += 27
        y = 92 + 40 + max_tag * 27 + 10
        for line in dl:
            b.append(txt(line, pad, y, 15.5, 500, c["muted"]))
            y += 24
        short = url.replace("https://www.", "")
        b.append(txt(short, pad, CH - 30, 13.5, 750, c["accent"]))
        sw = T.width(short, 13.5, 750)
        b.append(arrow(pad + sw + 10, CH - 34.5, c["accent"], 11, 2))
        title = f"{name}: {cat.title()}. {tag} {desc}"
        out[slug] = (svg(CW, CH, "".join(b), title), title, url)
    return out


def capabilities(c):
    left, right, rw = 0, 360, 640
    y, rows = 0, []
    for i, (title, desc) in enumerate(CAPABILITIES):
        top = y + 34
        r = [f'<rect x="0" y="{y}" width="{W}" height="1.2" fill="{c["line"]}"/>',
             txt(f"{i + 1:02d}", left, top + 10, 13, 900, c["accent"], track=0.14)]
        tl = T.wrap(title, 22, 850, 300)
        for k, line in enumerate(tl):
            r.append(txt(line, left + 44, top + 12 + k * 30, 22, 850, c["text"]))
        p, n = rich_para(desc, right, top + 10, 17, rw, 27.5, c["muted"], c["soft"])
        r.append(p)
        h = max(len(tl) * 30, n * 27.5) + 50
        rows.append("".join(r))
        y += h
    rows.append(f'<rect x="0" y="{y}" width="{W}" height="1.2" fill="{c["line"]}"/>')
    H = math.ceil(y + 4)
    alt = " ".join(f"{t}: {re.sub(r'[*]{2}', '', d)}" for t, d in CAPABILITIES)
    return svg(W, H, "".join(rows), alt)


def toolkit(c):
    y, out = 0, []
    lx, px, maxx = 0, 230, W
    for label, items in TOOLS:
        out.append(txt(label, lx, y + 31, 12.5, 850, c["muted"], track=0.15))
        x, row_y = px, y
        for it in items:
            tw = T.width(it, 15.5, 700)
            pw = tw + 32
            if x + pw > maxx:
                x, row_y = px, row_y + 54
            out.append(f'<rect x="{x + 0.75:.1f}" y="{row_y + 0.75:.1f}" width="{pw - 1.5:.1f}" '
                       f'height="44" rx="22" fill="{c["panel"]}" stroke="{c["line"]}" '
                       f'stroke-width="1.5"/>')
            out.append(txt(it, x + 16, row_y + 28.5, 15.5, 700, c["soft"]))
            x += pw + 9
        y = row_y + 66
    alt = ". ".join(f"{label.title()}: {', '.join(items)}" for label, items in TOOLS)
    return svg(W, math.ceil(y - 18), "".join(out), alt)


def cta(c):
    pad = 56
    tl = T.wrap(CTA_TITLE, 34, 900, W - 2 * pad)
    bl = T.wrap(CTA_BODY, 18.5, 500, 760)
    H = 70 + len(tl) * 44 + 14 + len(bl) * 29 + 76
    b = [
        f'<defs><linearGradient id="cg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{c["accent"]}" stop-opacity="0.16"/>'
        f'<stop offset="0.6" stop-color="{c["accent2"]}" stop-opacity="0.05"/>'
        f'<stop offset="1" stop-color="{c["accent2"]}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="cb" x1="0" x2="1"><stop offset="0" stop-color="{c["accent"]}"/>'
        f'<stop offset="1" stop-color="{c["accent2"]}"/></linearGradient></defs>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="{c["panel"]}"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="url(#cg)"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" '
        f'stroke="url(#cb)" stroke-width="1.6" stroke-opacity="0.7"/>',
    ]
    y = 84
    for line in tl:
        b.append(txt(line, pad, y, 34, 900, c["text"], track=-0.01))
        y += 44
    y += 4
    for line in bl:
        b.append(txt(line, pad, y, 18.5, 500, c["soft"]))
        y += 29
    y += 26
    b.append(txt(CTA_ACTION, pad, y, 17, 850, c["accent"]))
    aw = T.width(CTA_ACTION, 17, 850)
    b.append(arrow(pad + aw + 12, y - 6, c["accent"], 14, 2.4))
    return svg(W, H, "".join(b), f"{CTA_TITLE} {CTA_BODY} {CTA_ACTION}.")


# --------------------------------------------------------------------------
# README
# --------------------------------------------------------------------------


def pic(name, alt, width=None, height=None):
    a = html.escape(alt, quote=True)
    size = (f' width="{width}"' if width else "") + (f' height="{height}"' if height else "")
    return (f'<picture><source media="(prefers-color-scheme: dark)" '
            f'srcset="assets/dark/{name}.svg"><img src="assets/light/{name}.svg" '
            f'alt="{a}"{size}></picture>')


def main():
    alts, cards, btn_sizes = {}, {}, {}
    for theme, c in THEMES.items():
        d = ROOT / "assets" / theme
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.svg"):
            f.unlink()
        (d / "header.svg").write_text(header(c))
        for slug, label, url, primary in LINKS:
            s, w, h = button(c, label, primary)
            (d / f"{slug}.svg").write_text(s)
            btn_sizes[slug] = (w, h)
        for key, (num, title, lead) in SECTIONS.items():
            (d / f"section-{key}.svg").write_text(section(c, num, title, lead))
            alts[f"section-{key}"] = f"{num}. {title}." + (f" {lead}" if lead else "")
        cards = platform_cards(c)
        for slug, (s, _, _) in cards.items():
            (d / f"platform-{slug}.svg").write_text(s)
        (d / "capabilities.svg").write_text(capabilities(c))
        (d / "toolkit.svg").write_text(toolkit(c))
        (d / "cta.svg").write_text(cta(c))

    cap_alt = re.search(r"<title>(.*?)</title>", capabilities(THEMES["light"])).group(1)
    tool_alt = re.search(r"<title>(.*?)</title>", toolkit(THEMES["light"])).group(1)
    head_alt = re.search(r"<title>(.*?)</title>", header(THEMES["light"])).group(1)
    cta_alt = re.search(r"<title>(.*?)</title>", cta(THEMES["light"])).group(1)

    def un(s):
        return html.unescape(s)

    btns = "&nbsp;".join(
        f'<a href="{url}">{pic(slug, label, height=44)}</a>' for slug, label, url, _ in LINKS)
    slugs = list(cards)
    rows = []
    for i in range(0, len(slugs), 2):
        pair = []
        for s in slugs[i:i + 2]:
            _, title, url = cards[s]
            pair.append(f'<a href="{url}">{pic("platform-" + s, title, width="49%")}</a>')
        rows.append(f'<p align="center">\n  {" ".join(pair)}\n</p>')
    sp = "<br>"

    readme = f"""<!--
  Generated by scripts/build.py: edit the CONTENT section there and re-run it.
  Panels are SVG with text set in Nunito (SIL OFL 1.1, see fonts/OFL.txt).
-->

<a href="{CTA_URL}">{pic("header", un(head_alt), width="100%")}</a>

<p align="center">
  {btns}
</p>

{sp}

{pic("section-build", alts["section-build"], width="100%")}

{chr(10).join(rows)}

{sp}

{pic("section-do", alts["section-do"], width="100%")}

{pic("capabilities", un(cap_alt), width="100%")}

{sp}

{pic("section-tools", alts["section-tools"], width="100%")}

{pic("toolkit", un(tool_alt), width="100%")}

{sp}

<a href="{CTA_URL}">{pic("cta", un(cta_alt), width="100%")}</a>
"""
    (ROOT / "README.md").write_text(readme)
    print("built", sum(1 for _ in (ROOT / "assets").rglob("*.svg")), "SVGs and README.md")


if __name__ == "__main__":
    main()
