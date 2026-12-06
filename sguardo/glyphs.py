"""Atlante dei glifi generato a runtime (nessun asset esterno)."""
import numpy as np
import pygame

CELL = 64
COLS, ROWS = 16, 6
FIRST = 32  # primo codice ASCII dell'atlante

_FONT_CANDIDATES = "dejavusansmono,consolas,menlo,liberationmono,couriernew,lucidaconsole,monospace"


def make_font(size, bold=True):
    pygame.font.init()
    path = pygame.font.match_font(_FONT_CANDIDATES, bold=bold)
    if path:
        return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def build_atlas_pixels():
    """Ritorna (array uint8 [ROWS*CELL, COLS*CELL], ramp_indices, ink_by_code)."""
    font = make_font(int(CELL * 0.84))
    surf = pygame.Surface((COLS * CELL, ROWS * CELL), pygame.SRCALPHA)
    ascent = font.get_ascent()
    for i in range(COLS * ROWS):
        code = FIRST + i
        if code > 126:
            break
        g = font.render(chr(code), True, (255, 255, 255))
        cx = (i % COLS) * CELL + CELL // 2
        cy = (i // COLS) * CELL
        top = cy + int(CELL * 0.5 - ascent * 0.56)
        surf.blit(g, (cx - g.get_width() // 2, top))
    alpha = pygame.surfarray.pixels_alpha(surf).T.copy()  # [y,x]
    ink = {}
    for i in range(95):
        r, c = divmod(i, COLS)
        ink[FIRST + i] = float(alpha[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL].mean())
    return alpha, ink


def make_ramp(ink, n=16):
    cand = ".'`,:;-~^_\"!i|/\\()+=<>*xX?#%&8$@M"
    order = sorted(cand, key=lambda ch: ink.get(ord(ch), 0.0))
    # scegli n glifi equidistanti per densita' di inchiostro
    vals = np.array([ink[ord(c)] for c in order])
    targets = np.linspace(vals.min(), vals.max(), n)
    used, out = set(), []
    for t in targets:
        k = int(np.argmin(np.abs(vals - t)))
        while order[k] in used and k < len(order) - 1:
            k += 1
        used.add(order[k])
        out.append(order[k])
    return [ord(c) - FIRST for c in out]


def gi(ch):
    return ord(ch) - FIRST
