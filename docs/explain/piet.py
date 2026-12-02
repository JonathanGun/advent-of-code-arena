#!/usr/bin/env python3
"""Trace a Piet image and draw it annotated, for docs/piet.md and the website. Python stdlib only.

    python3 docs/explain/piet.py dump <image.png> <input file>
        run the image on the input and list every colour block that executed a command, in the
        order it first ran: codels, colour, the command it hands to the next block, how often,
        and the top of the stack after it the first time. A short run also lists every command
        with the stack after it. Then the blocks that never ran one. Use it to find the phases.

    python3 docs/explain/piet.py svg <spec.json> <image.png> <input file>
        trace the run and write <spec>.svg next to the spec: the image with each section's
        codels outlined and numbered, the path the run took, and the legend from the spec.
        The image goes in as a data URI, so the SVG stands alone, also inside an <img>.

Name the spec after the entry's whole path, e.g. docs/explain/2026/01/a/JonathanGun/baseline.png.json:
score.py links docs/explain/<entry path>.svg from the entry on the website.

A spec is {"title", "summary", "path": bool, "sections": [{"title", "text", "rects"}]}. rects are
[x0, y0, x1, y1] codel rectangles, inclusive; black codels in them are dropped and every colour
block they touch is taken whole. Optional per section: "at": [x, y] puts its number on that
codel, and "idle": true says the run never enters it. Sections are numbered in order. The svg
command warns when a block the run passed through is in no section, or an idle section isn't.
Trace a puzzle example: inputs are never committed, so keep the input file outside the repo.

The interpreter below mirrors score.py's run_piet step for step (run_piet has no hook to watch
it), and every trace checks that it printed what run_piet prints.
"""
import base64
import html
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("score", ROOT / "score.py")
score = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(score)
WHITE, BLACK, PIET, DX, DY = score.WHITE, score.BLACK, score.PIET, score.DX, score.DY

OPS = {(0, 1): "push", (0, 2): "pop", (1, 0): "add", (1, 1): "subtract", (1, 2): "multiply",
       (2, 0): "divide", (2, 1): "mod", (2, 2): "not", (3, 0): "greater", (3, 1): "pointer",
       (3, 2): "switch", (4, 0): "duplicate", (4, 1): "roll", (4, 2): "in(number)",
       (5, 0): "in(char)", (5, 1): "out(number)", (5, 2): "out(char)"}
HUES = ["red", "yellow", "green", "cyan", "blue", "magenta"]


def colour_name(c):
    if c == WHITE:
        return "white"
    if c == BLACK:
        return "black"
    hue, light = PIET[c]
    return ["light ", "", "dark "][light] + HUES[hue]


class Trace:
    """One run: the codel grid, its colour blocks, and what each block did."""

    def __init__(self, path, stdin):
        w, h, px = score.read_png(path)
        g = score.codel_size(w, h, px)
        self.png, self.W, self.H = Path(path).read_bytes(), w // g, h // g
        W, H = self.W, self.H
        self.grid = grid = [px[y * g * w + x * g] for y in range(H) for x in range(W)]
        self.label, self.blocks = label, blocks = [-1] * (W * H), []  # block: (cells, colour, exits)
        for start in range(W * H):
            if label[start] >= 0 or grid[start] in (WHITE, BLACK):
                continue
            label[start], todo, cells = len(blocks), [start], []
            while todo:
                i = todo.pop()
                cells.append((i % W, i // W))
                for nx, ny in ((i % W + 1, i // W), (i % W - 1, i // W), (i % W, i // W + 1), (i % W, i // W - 1)):
                    j = ny * W + nx
                    if 0 <= nx < W and 0 <= ny < H and label[j] < 0 and grid[j] == grid[start]:
                        label[j] = len(blocks)
                        todo.append(j)
            exits = []
            for dp in range(4):
                far = max(DX[dp] * x + DY[dp] * y for x, y in cells)
                edge = [(x, y) for x, y in cells if DX[dp] * x + DY[dp] * y == far]
                exits.append([max(edge, key=lambda c, d=(dp + side) % 4: DX[d] * c[0] + DY[d] * c[1])
                              for side in (3, 1)])
            blocks.append((cells, grid[start], exits))
        self.runs = {}  # block -> [times it ran a command, first step, set of commands, stack top first time]
        self.moves = set()  # (codel, codel) pairs the run stepped between, for the path
        self.visited = set()  # blocks the run passed through, commands or not
        self.halt = None  # the block the program ended in
        self.steps, self.log = 0, []  # log: (block, command, stack top after) for the first 400 commands
        self.out = self._run(stdin)
        want = score.run_piet(w, h, px, stdin).decode()
        assert self.out == want, f"tracer printed {self.out!r}, score.py prints {want!r}"

    def colour(self, x, y):
        return self.grid[y * self.W + x] if 0 <= x < self.W and 0 <= y < self.H else BLACK

    def _run(self, stdin):
        x = y = dp = cc = pos = 0
        stack, out, text = [], [], stdin.decode(errors="replace")
        colour, label, blocks, moves = self.colour, self.label, self.blocks, self.moves
        if colour(0, 0) == BLACK:
            return ""
        while True:
            if colour(x, y) == WHITE:
                seen = set()
                while colour(x, y) == WHITE:
                    if (x, y, dp) in seen:
                        return "".join(out)
                    seen.add((x, y, dp))
                    if colour(x + DX[dp], y + DY[dp]) == BLACK:
                        cc, dp = cc ^ 1, (dp + 1) % 4
                    else:
                        moves.add(((x, y), (x + DX[dp], y + DY[dp])))
                        x, y = x + DX[dp], y + DY[dp]
                continue
            b = label[y * self.W + x]
            self.visited.add(b)
            cells, here, exits = blocks[b]
            size = len(cells)
            for attempt in range(8):
                nx, ny = exits[dp][cc][0] + DX[dp], exits[dp][cc][1] + DY[dp]
                there = colour(nx, ny)
                if there != BLACK:
                    break
                if attempt % 2:
                    dp = (dp + 1) % 4
                else:
                    cc ^= 1
            else:
                self.halt = b
                return "".join(out)
            moves.add(((x, y), tuple(exits[dp][cc])))
            moves.add((tuple(exits[dp][cc]), (nx, ny)))
            x, y = nx, ny
            if there == WHITE:
                continue
            op = ((PIET[there][0] - PIET[here][0]) % 6, (PIET[there][1] - PIET[here][1]) % 3)
            self.steps += 1
            run = self.runs.setdefault(b, [0, self.steps, set(), None])
            run[0] += 1
            run[2].add(OPS.get(op, "none"))
            n = len(stack)
            if op == (0, 1):
                stack.append(size)
            elif op == (0, 2) and n:
                stack.pop()
            elif op in ((1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (3, 0)) and n >= 2:
                a, c = stack[-2], stack[-1]
                if not (op in ((2, 0), (2, 1)) and c == 0):  # division by zero is skipped
                    stack[-2:] = [{(1, 0): lambda: a + c, (1, 1): lambda: a - c, (1, 2): lambda: a * c,
                                   (2, 0): lambda: a // c, (2, 1): lambda: a % c,
                                   (3, 0): lambda: int(a > c)}[op]()]
            elif op == (2, 2) and n:
                stack[-1] = int(not stack[-1])
            elif op == (3, 1) and n:
                dp = (dp + stack.pop()) % 4
            elif op == (3, 2) and n:
                cc ^= abs(stack.pop()) % 2
            elif op == (4, 0) and n:
                stack.append(stack[-1])
            elif op == (4, 1) and n >= 2 and 0 <= stack[-2] <= n - 2:
                rolls, depth = stack.pop(), stack.pop()
                if depth and rolls % depth:
                    r = rolls % depth
                    stack[-depth:] = stack[-r:] + stack[-depth:-r]
            elif op == (4, 2):
                m = score.NUMBER.match(text, pos)
                if m:
                    stack.append(int(m[1]))
                    pos = m.end()
            elif op == (5, 0) and pos < len(text):
                stack.append(ord(text[pos]))
                pos += 1
            elif op == (5, 1) and n:
                out.append(str(stack.pop()))
            elif op == (5, 2) and n and 0 <= stack[-1] <= 0x10FFFF:
                out.append(chr(stack.pop()))
            if run[3] is None:
                run[3] = (len(stack), stack[-6:])
            if self.steps <= 400:
                self.log.append((b, OPS.get(op, "none"), stack[-8:]))


def box(cells):
    xs, ys = [x for x, _ in cells], [y for _, y in cells]
    return f"({min(xs)},{min(ys)})" + (f"-({max(xs)},{max(ys)})" if len(cells) > 1 else "")


def dump(t):
    print(f"{t.W}x{t.H} codels, {len(t.blocks)} blocks, {len(t.runs)} ran, {t.steps} commands, printed {t.out!r}")
    for b, (count, first, ops, (depth, top)) in sorted(t.runs.items(), key=lambda kv: kv[1][1]):
        cells, c, _ = t.blocks[b]
        print(f"#{first:<6} {box(cells):<16} {len(cells):>3} {colour_name(c):<14} {'/'.join(sorted(ops)):<12} x{count:<6} "
              f"depth {depth:<5} top {top}")
    if t.steps <= 400:
        for b, op, top in t.log:
            print(f"  {str(min(t.blocks[b][0])):<9} {colour_name(t.blocks[b][1]):<14} {op:<12} {top}")
    if t.halt is not None:
        cells, c, _ = t.blocks[t.halt]
        print("halts in", colour_name(c), "block at", min(cells))
    idle = [b for b in range(len(t.blocks)) if b not in t.runs and b != t.halt]
    print(len(idle), "blocks never ran a command:", sum(len(t.blocks[b][0]) for b in idle), "codels")
    for b in idle:
        cells, c, _ = t.blocks[b]
        print(f"  {box(cells):<16} {len(cells):>3} {colour_name(c):<14} {'passed through' if b in t.visited else 'never reached'}")


WIDTH, PAD, LINE = 600, 16, 17  # px; the legend is monospace, so wrapping by character count holds
FONT = 'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"'


def sections(t, spec):
    """Each section's codels: its rectangles, grown to whole colour blocks. A codel goes to the first
    section that claims it. Warns about executed blocks no section covers and idle sections that ran."""
    owner, out = {}, []
    for s in spec["sections"]:
        cells = {(x, y) for x0, y0, x1, y1 in s["rects"] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                 if t.colour(x, y) != BLACK}
        for x, y in list(cells):
            if t.label[y * t.W + x] >= 0:
                cells |= set(t.blocks[t.label[y * t.W + x]][0])
        cells = {c for c in cells if owner.setdefault(c, len(out)) == len(out)}
        out.append(cells)
        ran = {t.label[y * t.W + x] for x, y in cells} & t.visited
        if s.get("idle") and ran:
            print(f"warning: section {s['title']!r} is marked idle but the run passed through it", file=sys.stderr)
    for b in t.visited:
        if not any(c in owner for c in t.blocks[b][0]):
            print(f"warning: block at {box(t.blocks[b][0])} ran but no section covers it", file=sys.stderr)
    return out


def outline(cells, k):
    """SVG path data along the border of a set of codels."""
    d = []
    for x, y in cells:
        for nx, ny, x0, y0, x1, y1 in ((x, y - 1, x, y, x + 1, y), (x, y + 1, x, y + 1, x + 1, y + 1),
                                       (x - 1, y, x, y, x, y + 1), (x + 1, y, x + 1, y, x + 1, y + 1)):
            if (nx, ny) not in cells:
                d.append(f"M{PAD + x0 * k} {PAD + y0 * k}L{PAD + x1 * k} {PAD + y1 * k}")
    return "".join(d)


def badge(cx, cy, n, r=9):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#111" stroke="#fff" stroke-width="1.5"/>'
            f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="{11 if n < 10 else 9}" font-weight="700" fill="#fff">{n}</text>')


def svg(t, spec):
    k = (WIDTH - 2 * PAD) // t.W
    w, h = t.W * k, t.H * k
    centre = lambda c: (PAD + c[0] * k + k / 2, PAD + c[1] * k + k / 2)  # noqa: E731
    png = base64.b64encode(t.png).decode()
    body = [f'<image href="data:image/png;base64,{png}" x="{PAD}" y="{PAD}" width="{w}" height="{h}" '
            'preserveAspectRatio="none" image-rendering="optimizeSpeed" style="image-rendering:pixelated"/>']
    if spec.get("path"):  # the run's path: thin line through codel centres, an arrow where a white slide ends
        lines, arrows = set(), []
        for a, b in t.moves:
            lines.add((min(a, b), max(a, b)))
            if t.colour(*a) == WHITE and t.colour(*b) != WHITE:
                (ax, ay), (bx, by) = centre(a), centre(b)
                mx, my, ux, uy, s = (ax + bx) / 2, (ay + by) / 2, (bx - ax) / k, (by - ay) / k, k * 0.75
                arrows.append(f"M{mx + ux * s / 2:.1f} {my + uy * s / 2:.1f}L{mx - ux * s / 2 - uy * s / 2:.1f} "
                              f"{my - uy * s / 2 + ux * s / 2:.1f}L{mx - ux * s / 2 + uy * s / 2:.1f} {my - uy * s / 2 - ux * s / 2:.1f}Z")
        d = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*centre(a), *centre(b)) for a, b in sorted(lines))
        body += [f'<path d="{d}" stroke="#fff" stroke-width="3" stroke-linecap="round" fill="none" opacity=".8"/>',
                 f'<path d="{d}" stroke="#111" stroke-width="1.2" stroke-linecap="round" fill="none"/>',
                 f'<path d="{"".join(arrows)}" fill="#111" stroke="#fff" stroke-width="1"/>']
    cells = sections(t, spec)
    for c in cells:
        d = outline(c, k)
        body += [f'<path d="{d}" stroke="#111" stroke-width="4" stroke-linecap="square" fill="none"/>',
                 f'<path d="{d}" stroke="#fff" stroke-width="1.6" stroke-linecap="square" fill="none"/>']
    for n, (s, c) in enumerate(zip(spec["sections"], cells), 1):
        at = tuple(s.get("at") or min(c, key=lambda p: (p[1], p[0])))
        body.append(badge(*centre(at), n))

    y, chars = PAD + h + 30, (WIDTH - 2 * PAD - 26) // 7.4
    legend = [f'<text x="{PAD}" y="{y}" font-size="14" font-weight="700">{html.escape(spec["title"])}</text>']
    for line in textwrap.wrap(spec["summary"], int(chars + 26 / 7.4)):
        y += LINE
        legend.append(f'<text x="{PAD}" y="{y}" font-size="12">{html.escape(line)}</text>')
    y += 8
    for n, s in enumerate(spec["sections"], 1):
        y += LINE + 4
        legend.append(badge(PAD + 9, y - 4, n, 8))
        for i, line in enumerate(textwrap.wrap(f"{s['title']}. {s['text']}", int(chars))):
            if i == 0 and line.startswith(s["title"] + "."):
                line = f'<tspan font-weight="700">{html.escape(s["title"])}.</tspan>{html.escape(line[len(s["title"]) + 1:])}'
            else:
                line = html.escape(line)
            legend.append(f'<text x="{PAD + 26}" y="{y + i * LINE}" font-size="12">{line}</text>')
        y += i * LINE
    y += LINE + 8
    key = ("Outlines: the program's phases, numbered in run order. " if spec["sections"] else "") + (
        "Thin line: the path the interpreter took on an example input; an arrow marks where a white slide ends."
        if spec.get("path") else "")
    for line in textwrap.wrap(key, int(chars + 26 / 7.4)):
        legend.append(f'<text x="{PAD}" y="{y}" font-size="11" fill="#555">{html.escape(line)}</text>')
        y += LINE - 2
    height = y + PAD - 6
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" {FONT} fill="#111">'
            f'<title>{html.escape(spec["title"])}</title><desc>{html.escape(spec["summary"])}</desc>'
            f'<rect width="{WIDTH}" height="{height}" fill="#fff"/>' + "".join(body + legend) + "</svg>\n")


if __name__ == "__main__":
    mode, *args = sys.argv[1:] or [""]
    if mode == "dump":
        dump(Trace(args[0], Path(args[1]).read_bytes()))
    elif mode == "svg":
        spec_path = Path(args[0])
        spec_path.with_suffix(".svg").write_text(svg(Trace(args[1], Path(args[2]).read_bytes()), json.loads(spec_path.read_text())))
    else:
        sys.exit(__doc__)
