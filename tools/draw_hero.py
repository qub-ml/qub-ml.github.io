#!/usr/bin/env python3
"""Draw the lab hero illustration as SVG (960x720). Usage: draw.py {boundary|network} out.svg"""
import math, random, sys

W, H = 960, 720
RED, RED_SOFT = "#d6004f", "#f7c6d6"
BLUE, GREEN, INK, MUTED = "#315f8c", "#357766", "#2d2f33", "#646b73"
LINE, SOFT, PAPER = "#e3e7eb", "#f5f7f9", "#ffffff"
FONT = "Outfit, Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"


def head(title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">',
            f'<title>{title}</title>',
            '<defs><pattern id="dots" width="32" height="32" patternUnits="userSpaceOnUse">'
            '<circle cx="16" cy="16" r="1.2" fill="#d9dfe5"/></pattern></defs>',
            f'<rect width="{W}" height="{H}" fill="{SOFT}"/>',
            f'<rect width="{W}" height="{H}" fill="url(#dots)"/>']


def pill(x, y, text, color=INK, anchor="start", fill=PAPER, text_color=None, bold=False):
    w = 11.6 * len(text) + 36
    x0 = x if anchor == "start" else (x - w if anchor == "end" else x - w / 2)
    stroke = color if fill == PAPER else "none"
    return (f'<g><rect x="{x0:.1f}" y="{y - 23:.1f}" width="{w:.1f}" height="46" rx="23" fill="{fill}" '
            f'stroke="{stroke}" stroke-opacity="0.35" stroke-width="1.2"/>'
            f'<text x="{x0 + w / 2:.1f}" y="{y + 7.5:.1f}" text-anchor="middle" font-family="{FONT}" font-size="22" '
            f'font-weight="{600 if bold else 500}" fill="{text_color or color}">{text}</text></g>')


# ------------------------------------------------------------------ candidate A: decision boundary

def f(x):
    return 392 - 0.30 * (x - 480) + 66 * math.sin((x - 150) / 165)


def df(x):
    return -0.30 + 66 / 165 * math.cos((x - 150) / 165)


def offset_path(d):
    pts = []
    for x in range(-40, W + 41, 8):
        n = math.hypot(1, df(x))
        pts.append((x + d * df(x) / n, f(x) - d / n))
    return pts


def poly(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def dist(x, y):
    return min(math.hypot(x - bx, y - f(bx)) for bx in range(int(x) - 90, int(x) + 91, 3))


def boundary():
    rnd = random.Random(11)
    out = head("A decision boundary learned from noisy labels, with a certified margin")
    M = 40
    band = offset_path(M) + offset_path(-M)[::-1]
    out.append(f'<path d="{poly(band)}Z" fill="{GREEN}" fill-opacity="0.10"/>')
    for d in (M, -M):
        out.append(f'<path d="{poly(offset_path(d))}" fill="none" stroke="{GREEN}" stroke-opacity="0.55" '
                   f'stroke-width="1.4" stroke-dasharray="3 7" stroke-linecap="round"/>')
    out.append(f'<path d="{poly(offset_path(0))}" fill="none" stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>')

    reserved = [(610, 232, 96)]  # certified ball
    boxes = [(52, 58, 262, 128), (672, 98, 930, 168), (716, 540, 960, 720)]  # labels, open-set corner
    pts = []

    def sample(side, centres, n):
        tries = 0
        while n and tries < 6000:
            tries += 1
            cx, cy, s = rnd.choice(centres)
            x, y = rnd.gauss(cx, s), rnd.gauss(cy, s * 0.8)
            if not (36 < x < W - 36 and 36 < y < H - 36):
                continue
            if (y < f(x)) != (side == "top") or dist(x, y) < M + 16:
                continue
            if any(math.hypot(x - a, y - b) < r for a, b, r in reserved):
                continue
            if any(x0 - 14 < x < x1 + 14 and y0 - 14 < y < y1 + 14 for x0, y0, x1, y1 in boxes):
                continue
            if any(math.hypot(x - a, y - b) < 27 for a, b, *_ in pts):
                continue
            pts.append((x, y, side, rnd.uniform(6.2, 9.2)))
            n -= 1

    sample("top", [(250, 190, 95), (470, 150, 90), (720, 110, 70), (120, 330, 60)], 44)
    sample("bottom", [(700, 520, 95), (470, 590, 90), (250, 610, 70), (860, 380, 55)], 44)

    # label noise: a handful of samples carry the other class's label
    noisy = set()
    for side, picks in (("top", [(330, 250), (560, 90), (200, 150), (90, 250)]),
                        ("bottom", [(620, 600), (800, 480), (380, 650), (540, 500)])):
        for px, py in picks:
            cand = [i for i, p in enumerate(pts) if p[2] == side and i not in noisy]
            noisy.add(min(cand, key=lambda i: math.hypot(pts[i][0] - px, pts[i][1] - py)))

    for i, (x, y, side, r) in enumerate(pts):
        true_col = BLUE if side == "top" else RED
        if i in noisy:
            wrong = RED if side == "top" else BLUE
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 7:.1f}" fill="none" stroke="{wrong}" '
                       f'stroke-width="1.5" stroke-dasharray="3 4"/>')
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{wrong}" stroke="{PAPER}" stroke-width="2"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{true_col}" fill-opacity="0.88" '
                       f'stroke="{PAPER}" stroke-width="2"/>')

    # certified test point
    cx, cy, cr = 610, 232, 58
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{cr}" fill="{GREEN}" fill-opacity="0.12" stroke="{GREEN}" stroke-width="2"/>')
    out.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + cr * 0.707:.1f}" y2="{cy - cr * 0.707:.1f}" stroke="{GREEN}" stroke-width="1.6"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="9.5" fill="{INK}" stroke="{PAPER}" stroke-width="2.5"/>')

    # open-set samples: outside both classes
    for x, y in [(792, 628), (836, 596), (884, 626), (858, 574), (914, 588)]:
        s = 7
        out.append(f'<path d="M{x - s},{y - s} L{x + s},{y + s} M{x - s},{y + s} L{x + s},{y - s}" stroke="{MUTED}" '
                   f'stroke-width="2.4" stroke-linecap="round"/>')

    # labels with leaders
    nx, ny = min(((p[0], p[1]) for i, p in enumerate(pts) if i in noisy and p[2] == "top"),
                 key=lambda p: math.hypot(p[0] - 200, p[1] - 150))
    out.append(f'<path d="M160,112 L{nx - 6:.1f},{ny - 16:.1f}" stroke="{RED}" stroke-width="1.3" stroke-opacity="0.7"/>')
    out.append(pill(70, 92, "noisy label", RED))
    out.append(f'<path d="M{cx + 44},{cy - 44} L700,152" stroke="{GREEN}" stroke-width="1.3" stroke-opacity="0.8"/>')
    out.append(pill(690, 132, "certified radius", GREEN))
    out.append(pill(842, 674, "open-set samples", MUTED, anchor="middle"))
    bx = 300
    out.append(pill(bx - 40, f(bx) + 4, "decision boundary", INK, anchor="middle", fill=INK, text_color=PAPER))
    out.append("</svg>")
    return "\n".join(out)


# ------------------------------------------------------------------ candidate B: refined network

def network():
    rnd = random.Random(5)
    out = head("Imperfect inputs pass through robust learning to certified outputs")
    xl, xm, xr = 150, 480, 810
    left = [(xl + rnd.uniform(-14, 14), 168 + i * 56) for i in range(9)]
    noisy = {1, 4, 7}
    mid = [(xm + rnd.uniform(-46, 46), 222 + i * 68, rnd.uniform(11, 16)) for i in range(6)]
    right = [(xr + rnd.uniform(-10, 10), 248 + i * 96) for i in range(4)]

    out.append(f'<rect x="{xm - 118}" y="150" width="236" height="484" rx="34" fill="{PAPER}" fill-opacity="0.72" '
               f'stroke="{RED}" stroke-width="2.6"/>')

    def link(a, b, color, width, opacity, dash=""):
        (x1, y1), (x2, y2) = a, b
        c = (x2 - x1) * 0.5
        d = f' stroke-dasharray="{dash}"' if dash else ""
        return (f'<path d="M{x1:.1f},{y1:.1f} C{x1 + c:.1f},{y1:.1f} {x2 - c:.1f},{y2:.1f} {x2:.1f},{y2:.1f}" fill="none" '
                f'stroke="{color}" stroke-width="{width}" stroke-opacity="{opacity}" stroke-linecap="round"{d}/>')

    for i, p in enumerate(left):
        targets = rnd.sample(range(6), 2 if i in noisy else 3)
        for t in targets:
            q = (mid[t][0], mid[t][1])
            out.append(link(p, q, RED, 1.6, 0.55, "2 6") if i in noisy else link(p, q, "#aab4bf", 1.5, 0.7))
    for j, (x, y) in enumerate(right):
        for t in rnd.sample(range(6), 3):
            out.append(link((mid[t][0], mid[t][1]), (x, y), GREEN, 1.6, 0.5))

    for i, (x, y) in enumerate(left):
        if i in noisy:
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="15" fill="none" stroke="{RED}" stroke-width="1.4" stroke-dasharray="3 4"/>')
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="8.5" fill="{RED_SOFT}" stroke="{RED}" stroke-width="2"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="8.5" fill="{PAPER}" stroke="#8a96a3" stroke-width="2"/>')
    for x, y, r in mid:
        out.append(f'<circle cx="{x:.1f}" cy="{y}" r="{r:.1f}" fill="{BLUE}" stroke="{PAPER}" stroke-width="3"/>')
    for x, y in right:
        out.append(f'<circle cx="{x:.1f}" cy="{y}" r="24" fill="{GREEN}" fill-opacity="0.12" stroke="{GREEN}" stroke-width="1.6"/>')
        out.append(f'<circle cx="{x:.1f}" cy="{y}" r="12" fill="{GREEN}" stroke="{PAPER}" stroke-width="3"/>')
        out.append(f'<path d="M{x - 5:.1f},{y} l3.6,3.8 l6.6,-7.4" fill="none" stroke="{PAPER}" stroke-width="2.2" '
                   f'stroke-linecap="round" stroke-linejoin="round"/>')

    out.append(pill(xl, 100, "imperfect inputs", MUTED, anchor="middle"))
    out.append(pill(xm, 150, "robust learning", RED, anchor="middle", fill=RED, text_color=PAPER))
    out.append(pill(xr, 100, "certified outputs", GREEN, anchor="middle"))
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    kind, path = sys.argv[1], sys.argv[2]
    open(path, "w", encoding="utf-8").write({"boundary": boundary, "network": network}[kind]() + "\n")
