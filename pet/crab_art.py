"""Drawing data for the 2D crab. Pure Python (only math): no tkinter.

Everything is in sprite units on a 30 x 26 grid (y down, feet on y = 26). Rectangles are (x, y, w, h, colour).
Draw them in list order, rounding each EDGE to a pixel.

    parts(outfit, state, frame, ...)  -> (body, upright)
    rects(outfit, state, frame, ...)  -> body + upright

Both lists are already turned for walls and ceiling and mirrored for dirn < 0: do not turn them again.
For 'floor' and 'ceil' the sprite box is 30 x 26 units, for 'left' and 'right' it is 26 x 30.
Pixel origin of unit (0, 0): floor (PAD, TOP_PAD), ceil (PAD, PAD), left (PAD, PAD), right (TOP_PAD, PAD).
`upright` holds the symbols (?, !, z, hearts, terminal, coffee): only their place turns, they never come out sideways.
The happy hop, picked-up bob, dizzy sway, error shake and angry stomp are part of the drawing.
"""
import math

SPR_W, SPR_H = 30, 26
FRAMES, FRAME_MS = 24, 90

OUTFITS = ['other', 'chef', 'pirate', 'dev', 'student', 'manager', 'wizard', 'ninja', 'viking', 'santa']
STATES = ['idle', 'walk', 'work', 'wave', 'happy', 'picked', 'dizzy', 'sad', 'sleep', 'look', 'yawn', 'oops',
          'hello', 'greet', 'petted', 'stretch', 'joy', 'collapsed', 'angry']
ITEMS = ['lens', 'hammer', 'term', 'cup']
NO_ITEM = ('wave', 'picked', 'dizzy', 'sleep', 'oops', 'hello', 'greet', 'petted', 'stretch', 'joy', 'collapsed', 'angry')

CLAY, LIGHT, DARK = '#d97757', '#e9906f', '#bf6045'
INK, WHITE, BLUSH, TEAR, TONGUE = '#2a2220', '#ffffff', '#ee8b82', '#7cc4ff', '#ff8fa3'

# highest point of each outfit's headwear: symbols are placed above it
HEAD_TOP = {'other': 10, 'chef': 1.5, 'pirate': 9, 'dev': 8, 'student': 5, 'manager': 8,
            'wizard': .5, 'ninja': 10, 'viking': 4, 'santa': 1}
HIDDEN_EYE = {'pirate': 1}  # 0 = left eye, 1 = right eye


# ---------------------------------------------------------------- helpers
def _shift(rects, dx=0, dy=0):
    return [(x + dx, y + dy, w, h, c) for x, y, w, h, c in rects]


def _edge(rects, colour=INK, t=.5):
    """An outline: every rect grown by t in `colour`, all drawn before the rects themselves."""
    return [(x - t, y - t, w + 2 * t, h + 2 * t, colour) for x, y, w, h, _ in rects] + list(rects)


def _pix(x, y, rows, pal, u=1.0):
    return [(x + i * u, y + j * u, u, u, pal[ch]) for j, row in enumerate(rows) for i, ch in enumerate(row) if ch in pal]


def _glyph(rows, pal, u=1.0, outline=True):
    r = _pix(-len(rows[0]) * u / 2, -len(rows) * u / 2, rows, pal, u)
    return _edge(r) if outline else r


# ---------------------------------------------------------------- symbols
HEART = ['.pp.pp.', 'pwppppp', 'ppppppp', '.ppppp.', '..ppp..', '...p...']
STAR = ['...y...', '..yyy..', 'yyyyyyy', '.yyyyy.', '..yyy..', '.yy.yy.', '.y...y.']
QUESTION = ['.####.', '##..##', '##..##', '...##.', '..##..', '......', '..##..']
BANG = ['##', '##', '##', '##', '..', '##']
ZED = ['#####', '...#.', '..#..', '.#...', '#####']
ANGER = ['..#.#..', '..#.#..', '###.###', '.......', '###.###', '..#.#..', '..#.#..']


def symbol(kind, size=1.0, step=0):
    """Rects of one symbol centred on (0, 0). `step` animates the working dots."""
    if kind == '?':
        return _glyph(QUESTION, {'#': '#ffc531'}, size)
    if kind == '!':
        return _glyph(BANG, {'#': '#ff5a5f'}, size)
    if kind == 'z':
        return _glyph(ZED, {'#': '#8fb0ff'}, size)
    if kind == 'heart':
        return _glyph(HEART, {'p': '#ff5d7e', 'w': WHITE}, .5 * size)
    if kind == 'star':
        return _glyph(STAR, {'y': '#ffd24a'}, .5 * size)
    if kind == 'anger':
        return _glyph(ANGER, {'#': '#ff4a50'}, .7 * size, outline=False)  # an outline would fill its gaps
    if kind == 'steam':
        return _edge([(-1.5, -.5, 3, 1.5, '#eef1f7'), (-1, -1.5, 1.5, 1, '#eef1f7'), (.5, -1, 1, .5, '#eef1f7')], '#8d95a8')
    if kind == 'dots':
        out = []
        for i in range(3):
            on = i == step % 3
            x, y, c = (i - 1) * 4 - 1.25, -2 if on else -1.25, '#6f8fe0' if on else '#e6ebf5'
            out += _edge([(x + .5, y, 1.5, 2.5, c), (x, y + .5, 2.5, 1.5, c)])
        return out
    raise ValueError(kind)


# ---------------------------------------------------------------- tool items (right claw, drawn at claw y = 14)
def _lens(f):
    sh = -.5 if f % 12 >= 6 else 0
    ring = [(26, 7, 3, 1, '#cfd3d9'), (26, 11, 3, 1, '#9aa0a6'), (25, 8, 1, 3, '#cfd3d9'), (29, 8, 1, 3, '#9aa0a6'),
            (26, 8, 3, 3, '#a9d6f5'), (26, 8, 1, 1, WHITE)]
    handle = [(25.5, 11.5, 1.5, 1, '#8b5a2b'), (25, 12.5, 1.5, 2, '#8b5a2b')]
    return _shift(_edge(ring + handle), sh, 0)


def _hammer(f):
    if f % 8 < 4:  # raised
        r = [(25.5, 10, 1.5, 4.5, '#a06a38'), (23.5, 7, 6, 3, '#aab0bb'), (23.5, 7, 6, 1, '#d5d9e0'), (28.5, 7, 1, 3, '#7d838d')]
    else:  # struck
        r = [(25.5, 12, 1.5, 2.5, '#a06a38'), (24, 9.5, 6, 3, '#aab0bb'), (24, 9.5, 6, 1, '#d5d9e0'), (29, 9.5, 1, 3, '#7d838d')]
    return _edge(r)


def _term(f):
    r = [(-3.5, -3, 7, 6, '#aab1bf'), (-3, -2, 6, 4.5, '#22252d'), (-2.5, -1.5, 1, 1, '#7fe08a'),
         (-1.5, -.5, 1, 1, '#7fe08a'), (-2.5, .5, 1, 1, '#7fe08a')]
    if f % 8 < 4:
        r.append((0, .5, 2, 1, '#e6e8ee'))
    return [(-4, -3.5, 8, 7, INK)] + r


def _cup(f):
    mug = [(-2.5, -1, 4, 4, '#f4f3ee'), (1.5, -.5, 1.5, .5, '#f4f3ee'), (2.5, 0, .5, 1, '#f4f3ee'), (1.5, 1, 1.5, .5, '#f4f3ee')]
    out = _edge(mug) + [(-2, -.5, 3, 1, '#6b3f1d'), (-2.5, 2.5, 4, .5, '#c9ccd6')]
    a = (f // 4) % 2 * .5
    steam = [(-1.5 + a, -3, .5, 1, '#cfd8e6'), (-1 - a, -4, .5, 1, '#cfd8e6'), (.5 - a, -3.5, .5, 1, '#cfd8e6')]
    return out + [(x, y, w, h, '#9fabc4') for x, y, w, h, _ in steam]


# ---------------------------------------------------------------- outfits
# Each returns (clothes, headwear, prop): clothes go under the face, headwear over it
# (both move with the body); prop is held in the left claw (drawn for claw y = 14).
def _other(f):
    return [], [], []


def _chef(f):
    hat = [(10, 4, 4, 5, WHITE), (9.5, 5, 5, 3, WHITE), (13.5, 2, 5, 7, WHITE), (13, 3, 6, 5, WHITE),
           (18, 4, 4, 5, WHITE), (17.5, 5, 5, 3, WHITE)]
    hat = _edge(hat, '#a9aebd') + [(13, 5, .5, 3.5, '#d9dbe3'), (18.5, 5, .5, 3.5, '#d9dbe3')]
    hat += _edge([(10, 8.5, 12, 2.5, '#eceef3')], '#a9aebd') + [(10.5, 9, 11, .5, WHITE), (10, 10.5, 12, .5, '#c9ccd6')]
    scarf = [(10.5, 20, 9, 1, '#d64545'), (12, 21, 6, .5, '#d64545'), (13.5, 21.5, 3, 1, '#d64545'),
             (14, 20.5, 2, 1, '#a82f2f'), (14.5, 22.5, 1, .5, '#d64545')]
    spatula = [(4.5, 8, 1, 6.5, '#a06a38')]
    spatula += _edge([(3, 3.5, 4, 4.5, '#c3c8d1')], '#6b7078') + [(4, 4.5, .5, 2.5, '#6b7078'), (5.5, 4.5, .5, 2.5, '#6b7078'),
                                                                (3, 3.5, 4, .5, '#e6e9ee')]
    return scarf, hat, spatula


def _pirate(f):
    shirt = [(7, 20, 16, 1.5, '#3a2a22'), (13.5, 20, 3, 1.5, '#f5c542'), (14.5, 20.5, 1, .5, '#3a2a22')]
    head = [(7, 9.5, 16, 2.5, '#c0392b'), (8, 9, 14, .5, '#c0392b'), (7, 12, 16, .5, '#962d22'),
            (10, 10, 1, 1, '#f4f3ee'), (14, 10.5, 1, 1, '#f4f3ee'), (19, 10, 1, 1, '#f4f3ee'),
            (5.5, 10, 2, 2, '#c0392b'), (4.5, 11.5, 1.5, 1.5, '#962d22'), (4, 13, 1, 1, '#962d22')]
    patch = [(17, 13.5, 3.5, 4, '#1f1e1d'), (16.5, 14, 4.5, 3, '#1f1e1d'), (15.5, 12.5, 1, 1, '#1f1e1d'),
             (16, 13, 1, 1, '#1f1e1d'), (20.5, 13, 1, 1, '#1f1e1d'), (21.5, 12.5, 1.5, .5, '#1f1e1d'),
             (17.5, 14.5, 1, .5, '#4a4a55')]
    ear = [(21.5, 19, .5, 1.5, '#f5c542'), (22.5, 19, .5, 1.5, '#f5c542'), (22, 18.5, .5, .5, '#f5c542'), (22, 20.5, .5, .5, '#f5c542')]
    hook = _edge([(4.5, 8, 1, 4, '#c3c8d1'), (2, 7, 3.5, 1, '#c3c8d1'), (1, 8, 1, 2.5, '#c3c8d1'), (2, 10.5, 1, .5, '#c3c8d1')], '#5d626c')
    hook += [(3.5, 12, 3, 1, '#f5c542'), (4, 13, 2, 1.5, '#8b5a2b')]
    return shirt + ear, head + patch, hook


def _dev(f):
    hoodie = [(7, 20, 16, 2, '#4a5470'), (11, 20, 8, .5, '#39425a'), (12.5, 20.5, .5, 1.5, WHITE), (17, 20.5, .5, 1.5, WHITE)]
    phones = [(7, 8, 16, 1, '#39405a'), (6, 8.5, 1.5, 2.5, '#39405a'), (22.5, 8.5, 1.5, 2.5, '#39405a'), (8, 8, 14, .5, '#7c87a8')]
    for x in (5.5, 22):
        phones += [(x, 11, 2.5, 4, '#39405a'), (x + .5, 10.5, 1.5, .5, '#39405a')]
    phones += [(7, 12, 1, 2, '#e0556a'), (22, 12, 1, 2, '#e0556a')]
    code = [(1, 9, 2, .5, '#7fe08a'), (2, 10, 2, .5, '#8fb0ff'), (2, 11, 1.5, .5, '#7fe08a')]
    if f % 8 < 4:
        code.append((1, 12, 1, .5, '#e6e8ee'))
    laptop = _edge([(0, 8, 5, 5, '#8d95a8')], '#3b4252') + [(.5, 8.5, 4, 4, '#1d2a22')] + code
    laptop += [(0, 13, 6, 1, '#b9c0cf'), (0, 13.5, 6, .5, '#6d7486')]
    return hoodie, phones, laptop


def _student(f):
    scarf = [(7, 20, 16, 1.5, '#3f6fc0')] + [(x, 20, 1.5, 1.5, '#f5c542') for x in (8.5, 12, 15.5, 19)]
    scarf += [(9, 21.5, 2, 2, '#3f6fc0'), (9, 22.5, 2, .5, '#f5c542')]
    cap = [(10, 8, 10, 3, '#3d4666'), (10, 10.5, 10, .5, '#2b3048')]
    cap += _edge([(6, 6.5, 18, 1.5, '#4c577e'), (9, 5.5, 12, 3, '#4c577e')], '#252a40') + [(9, 5.5, 12, .5, '#8793bf'), (6, 6.5, 3, .5, '#8793bf'),
           (21, 6.5, 3, .5, '#8793bf'), (14, 5.5, 2, 1, '#f5c542'), (15, 6.5, 7.5, .5, '#f5c542'), (22, 6.5, 1, 4.5, '#f5c542'), (21.5, 11, 2, 1.5, '#e0a82e')]
    book = _edge([(0, 8.5, 6, 5, '#3f6fc0')], '#2d4f8f') + [(1, 9.5, 4, 3, '#f4f3ee'), (3, 9.5, .5, 3, '#a9a89f'),
            (1.5, 10, 1, .5, '#a9a89f'), (4, 10, .5, .5, '#a9a89f'), (1.5, 11, 1, .5, '#a9a89f'), (0, 13.5, 6, 1, '#f4f3ee')]
    return scarf, cap, book


def _manager(f):
    suit = [(7, 19.5, 5, 2.5, '#2c3e66'), (18, 19.5, 5, 2.5, '#2c3e66'), (12, 20, 6, 2, '#f4f3ee'),
            (11.5, 20, 1.5, 1, '#1f2a47'), (17, 20, 1.5, 1, '#1f2a47'), (12, 21, 1, 1, '#2c3e66'), (17, 21, 1, 1, '#2c3e66'),
            (14, 20, 2, .5, '#962d22'), (14.5, 20.5, 1, .5, '#d64545'), (14, 21, 2, 1.5, '#d64545'), (14.5, 22.5, 1, .5, '#d64545')]
    hair = [(9, 8.5, 12, 2, '#4a3326'), (10, 8, 9, .5, '#4a3326'), (7.5, 9.5, 2, 2.5, '#4a3326'), (20.5, 9.5, 2, 1.5, '#4a3326'),
            (8, 10.5, 15, .5, '#4a3326'), (12.5, 8.5, .5, 2, '#8a6247'), (14, 8.5, 5, .5, '#8a6247')]
    clip = _edge([(0, 7.5, 6, 6.5, '#a06a38')], '#5a3d2b') + [(.5, 8.5, 5, 5, '#f4f3ee'), (2, 7, 2, 1.5, '#9aa0a6'),
            (1.5, 10, 3, .5, '#7d838d'), (1.5, 11, 3, .5, '#7d838d'), (1.5, 12, 2, .5, '#3fa66a')]
    return suit, hair, clip


def _wizard(f):
    robe = [(7, 20, 16, 2, '#5a46a8'), (11, 20, 8, .5, '#8470d0'), (14, 20, 2, 1.5, '#ffd45e')]
    hat = [(9.5, 7, 11, 2, '#5a46a8'), (11, 5, 8, 2, '#5a46a8'), (12, 3, 6, 2, '#5a46a8'), (13, 1.5, 5.5, 1.5, '#5a46a8'),
           (16, .5, 4, 1.5, '#5a46a8'), (11.5, 5, 1, 2, '#7a64c8'), (12.5, 3, 1, 2, '#7a64c8'),
           (6, 9, 18, 1.5, '#4b3a8f'), (6, 9, 18, .5, '#8470d0'), (9.5, 8, 11, 1, '#3a2c70'),
           (14, 5.5, 1.5, .5, '#ffd45e'), (14.5, 5, .5, 1.5, '#ffd45e'), (16.5, 3, .5, 1.5, '#ffd45e'),
           (16, 3.5, 1.5, .5, '#ffd45e'), (17.5, 7.5, 1, 1, '#ffd45e')]
    wand = [(4.5, 7.5, 1, 7, '#8b5a2b')] + _edge([(4, 4, 2, 4, '#ffd45e'), (3, 5, 4, 2, '#ffd45e')], '#a8781c') + [(4.5, 5, 1, 1, WHITE)]
    if f % 12 < 6:
        wand += _edge([(1, 3, .5, .5, '#fff2b0'), (7, 2, .5, .5, '#fff2b0')], '#a8781c', .25)
    else:
        wand += _edge([(1.5, 7.5, .5, .5, '#fff2b0'), (5, 1.5, .5, .5, '#fff2b0')], '#a8781c', .25)
    return robe, hat, wand


def _ninja(f):
    gi = [(7, 20, 16, 2, '#2f2f3b'), (12, 20, 2, .5, '#555568'), (16, 20, 2, .5, '#555568'), (13, 20.5, 4, .5, '#555568'),
          (7, 21, 16, 1, '#c0392b'), (14, 21, 2, 1.5, '#962d22')]
    band = [(7, 9.5, 16, 3, '#2f2f3b'), (7, 9.5, 16, .5, '#555568'), (12, 10, 6, 2, '#c3c8d1'), (12, 10, 6, .5, '#e6e9ee'),
            (14, 11, 2, .5, '#6b7078'), (14.5, 10.5, 1, 1.5, '#6b7078')]
    w = .5 if f % 12 >= 6 else 0
    band += [(5.5, 10, 1.5, 1.5, '#2f2f3b'), (3.5, 10.5 + w, 2, 1, '#2f2f3b'), (2, 11.5 + w, 2, 1, '#2f2f3b'),
             (4, 12, 2, 1, '#2f2f3b'), (3, 13 - w, 1.5, 1, '#2f2f3b')]
    rows = ['...w...', '...ww..', '.#.ww..', '###o###', '..ww.#.', '..ww...', '...w...']
    star = _edge(_pix(0, 7, rows, {'#': '#9aa0aa', 'w': '#e6e9ee', 'o': '#2f2f3b'}), '#3d424c', .25)
    return gi, band, star


def _viking(f):
    beard = [(7, 19.5, 2.5, 2, '#c1662a'), (20.5, 19.5, 2.5, 2, '#c1662a'), (8, 20, 14, 2.5, '#c1662a'), (13, 22.5, 4, 1, '#c1662a'),
             (9, 22.5, 2, 2.5, '#c1662a'), (19, 22.5, 2, 2.5, '#c1662a'), (9, 23.5, 2, .5, '#f5c542'), (19, 23.5, 2, .5, '#f5c542'),
             (12, 20.5, .5, 2, '#a04e1c'), (17.5, 20.5, .5, 2, '#a04e1c'), (14.5, 21, 1, 2, '#a04e1c'), (11, 20, 8, .5, '#dc8442')]
    horns = _edge([(6, 8, 2.5, 2, '#f0e6c8'), (5, 6, 2, 2.5, '#f0e6c8'), (5, 4.5, 1, 1.5, '#f0e6c8'),
                   (21.5, 8, 2.5, 2, '#f0e6c8'), (23, 6, 2, 2.5, '#f0e6c8'), (24, 4.5, 1, 1.5, '#f0e6c8')], '#9d9070')
    helm = [(10, 6.5, 10, 1, '#9aa0aa'), (8, 7.5, 14, 3, '#9aa0aa'), (10, 7, 3, .5, '#d5d9e0'), (14, 6.5, 2, 4, '#c3c8d1'),
            (7, 10, 16, 1.5, '#6b7078'), (14.5, 11.5, 1, 1.5, '#6b7078')]
    helm += [(x, 10.5, .5, .5, '#d5d9e0') for x in (8.5, 11.5, 18, 21)]
    axe = [(3.5, 4, 1, 10.5, '#8a5a30')]
    axe += _edge([(1.5, 4.5, 2, 4, '#c3c8d1'), (.5, 4, 1, 5, '#c3c8d1'), (4.5, 5.5, .5, 2, '#9aa0aa')], '#4d525c') + [(.5, 4, .5, 5, '#eef1f5')]
    return beard, horns + helm, axe


def _santa(f):
    coat = [(7, 20, 16, 2, '#d64545'), (13.5, 20, 3, 2, '#f4f3ee'), (7, 20.5, 6.5, 1, '#2d2a2a'), (16.5, 20.5, 6.5, 1, '#2d2a2a'),
            (13.5, 20.5, 3, 1, '#f5c542'), (14.5, 21, 1, .5, '#2d2a2a')]
    hat = [(9, 6.5, 12, 3, '#d64545'), (11, 4.5, 10, 2, '#d64545'), (14, 3, 8, 1.5, '#d64545'), (19, 4.5, 3, 2, '#b93535'),
           (11.5, 5, 2, 1.5, '#e86a62')]
    hat += _edge([(7, 9, 16, 2, '#f4f3ee')], '#a9aebd') + _edge([(20, 1.5, 3, 3, '#f4f3ee'), (19.5, 2, 4, 2, '#f4f3ee')], '#a9aebd')
    gift = _edge([(0, 9.5, 6, 4.5, '#3f9d5a')], '#276b3c') + [(2.5, 9.5, 1, 4.5, '#f5c542'), (0, 11.5, 6, 1, '#f5c542'),
            (1, 8, 2, 1.5, '#f5c542'), (3, 8, 2, 1.5, '#f5c542'), (1.5, 8.5, .5, .5, '#a8781c'), (4, 8.5, .5, .5, '#a8781c')]
    return coat, hat, gift


_OUTFIT = {'other': _other, 'chef': _chef, 'pirate': _pirate, 'dev': _dev, 'student': _student, 'manager': _manager,
           'wizard': _wizard, 'ninja': _ninja, 'viking': _viking, 'santa': _santa}


def outfit_parts(outfit, frame=0):
    """(clothes, headwear, prop) rects of an outfit, unmoved."""
    return _OUTFIT.get(outfit, _other)(frame % FRAMES)


# ---------------------------------------------------------------- body and face
SWAY = .3  # sideways wobble: small enough that outstretched props stay inside the window at 5 px per unit


def pose(state, f):
    """All the movement of one frame."""
    p = {'ox': 0, 'oy': 0, 'bob': 0, 'left': 0, 'right': 0, 'step': 0, 'raise': None, 'dangle': False, 'gaze': 0, 'yawn': 0}
    if state in ('idle', 'look') and 12 <= f < 18:
        p['bob'] = .5 if state == 'look' else 1
    if state == 'walk':
        ph = (f // 3) % 2
        p['step'], p['bob'] = ph + 1, .5 * ph
    elif state == 'work':
        ph = (f // 3) % 2
        p['left'], p['right'] = (1, -.5) if ph == 0 else (-.5, 1)
    elif state in ('wave', 'hello', 'greet'):
        p['raise'] = 6 if f % 12 < 6 else 7.5
    elif state == 'happy':
        p['left'] = p['right'] = 1.5
        p['oy'] = -1.5 if f % 12 in (3, 4, 5, 6) else 0
    elif state == 'picked':
        p['dangle'], p['left'], p['right'] = True, -1, -1
        p['oy'] = 0 if f % 8 < 4 else .5
    elif state == 'dizzy':
        p['ox'] = round(math.sin(f / FRAMES * math.tau)) * SWAY
    elif state == 'sad':
        p['left'] = p['right'] = -1
    elif state == 'sleep':
        p['bob'] = 1 if f >= 12 else 0
    elif state == 'look':
        p['gaze'] = -1 if 3 <= f < 10 else 1 if 13 <= f < 20 else 0
    elif state == 'yawn':
        p['yawn'] = 2 if 7 <= f < 16 else 1 if 4 <= f < 19 else 0
        if p['yawn'] == 2:
            p['left'] = p['right'] = 1
    elif state == 'petted':
        p['left'], p['right'] = (.5, 0) if f % 8 < 4 else (0, .5)
    elif state == 'stretch':
        p['left'] = p['right'] = min(3.5, f * .5) if f < 18 else max(0, 3.5 - (f - 17) * .5)
    elif state == 'joy':
        p['left'], p['right'] = (3.5, 2) if f % 8 < 4 else (2, 3.5)
    elif state == 'collapsed':  # slumped: body down on short legs, claws on the ground side
        p['bob'], p['left'], p['right'] = 1.5, -1.5, -1.5
    elif state == 'angry':  # a little stomp: one foot up, then down with a bump
        ph = (f // 3) % 4
        p['step'] = 1 if ph == 0 else 2 if ph == 2 else 0
        p['bob'] = .5 if ph in (1, 3) else 0
        p['left'] = p['right'] = .5
    elif state == 'oops':
        p['ox'] = (SWAY if f % 4 < 2 else -SWAY) if f < 16 else 0
    return p


def _claw(x, y):
    return [(x, y, 4, 4, CLAY), (x, y, 4, .5, LIGHT), (x, y + 3.5, 4, .5, DARK)]


def _body(p, f):
    r, bob = [], p['bob']
    for i, x in enumerate((7, 11, 17, 21)):
        if p['dangle']:
            x += .5 if (f // 4 + i) % 2 else -.5
        up = 1 if p['step'] and i % 2 == p['step'] - 1 else 0
        r += [(x, 22 + bob, 2, 4 - up - bob, CLAY), (x, 25.5 - up, 2, .5, DARK)]
    r += _claw(3, 14 + bob - p['left'])
    if p['raise'] is None:
        r += _claw(23, 14 + bob - p['right'])
    else:  # raised high, held out so it clears the headwear
        top = p['raise']
        r += [(23, 13.5, 4, 3, CLAY), (23, 16, 4, .5, DARK), (24.5, top + 3.5, 3, 13 - top, CLAY)] + _claw(25, top)
    y = 10 + bob
    r += [(7, y, 16, 12, CLAY), (7, y, 16, .5, LIGHT), (7, y + 11.5, 16, .5, DARK)]
    return r


def _face(outfit, state, f, p, gaze, tired=False):
    r, b = [], p['bob']
    ey = 13 + b
    seen = [(i, x + gaze) for i, x in enumerate((10, 17)) if HIDDEN_EYE.get(outfit) != i]

    def eye(x, y, tall=3):
        r.extend([(x + .5, y + 1, 2, tall, INK), (x + .5, y + 1, 1, 1, WHITE)])

    def smile():
        r.extend([(14, 18.5 + b, .5, .5, INK), (14.5, 19 + b, 1, .5, INK), (15.5, 18.5 + b, .5, .5, INK)])

    if state == 'angry':  # puffed cheeks that bulge past the sides
        for x in (6, 20.5):
            r.extend([(x + .5, 17 + b, 2.5, 2.5, BLUSH), (x, 17.5 + b, 3.5, 1.5, BLUSH), (x + 1, 17 + b, 1, .5, '#ffb3ab')])
    elif state not in ('picked', 'oops', 'collapsed'):
        w = 2.5 if state == 'petted' else 2
        r.extend([(10 - w, 18 + b, w, 1, BLUSH), (20, 18 + b, w, 1, BLUSH)])
    if state == 'collapsed':  # X eyes, tongue out
        for _, x in seen:
            for i in range(5):
                r.extend([(x + .25 + i * .5, ey + 1 + i * .5, .5, .5, INK), (x + 2.25 - i * .5, ey + 1 + i * .5, .5, .5, INK)])
        r.extend([(13.5, 18.5 + b, 3, .5, INK), (14.5, 19 + b, 1.5, 1.5, TONGUE)])
    elif state == 'angry':  # frowny brows, small pout
        for i, x in seen:
            inner = 1 if i == 0 else -1
            for k in range(3):
                col = k if inner > 0 else 2 - k
                r.append((x + col, ey - .5 + k * .5, 1, .75, INK))
            eye(x, ey + .5, 2.5)
        r.extend([(14.5, 18.5 + b, 1, .5, INK), (14, 19 + b, .5, .5, INK), (15.5, 19 + b, .5, .5, INK)])
    elif state in ('happy', 'petted', 'joy'):
        for _, x in seen:
            x += .5
            r.extend([(x, ey + 2.5, .5, 1, INK), (x + .5, ey + 2, 1, .5, INK), (x + 1.5, ey + 2.5, .5, 1, INK)])
        if state == 'happy':
            smile()
        else:
            r.extend([(13.5, 18.5 + b, .5, .5, INK), (14, 19 + b, 2, 1, INK), (16, 18.5 + b, .5, .5, INK), (14.5, 19.5 + b, 1, .5, TONGUE)])
    elif state == 'stretch':  # eyes squeezed shut, a big yawn
        for _, x in seen:
            r.append((x, ey + 2.5, 3, .5, INK))
        if 4 <= f < 18:
            r.extend([(14, 18 + b, 2, 2.5, INK), (13.5, 18.5 + b, 3, 1.5, INK), (14.5, 19.5 + b, 1, .5, TONGUE)])
        else:
            smile()
    elif state == 'dizzy':
        spiral = ['kkkkk', '....k', 'kkk.k', 'k...k', 'kkkkk']
        for i, x in seen:
            rows = spiral
            for _ in range((f // 3 + i * 2) % 4):
                rows = [''.join(c) for c in zip(*rows[::-1])]
            r.extend(_pix(x - .25, ey + .5, rows, {'k': INK}, .7))
        r.extend((13 + i * .5, 19 + b + (.5 if (i + f // 3) % 2 else 0), .5, .5, INK) for i in range(8))
    elif state == 'sad':
        for _, x in seen:
            eye(x, ey + .5, 2.5)
        r.extend([(14.5, 18.5 + b, 1, .5, INK), (14, 19 + b, .5, .5, INK), (15.5, 19 + b, .5, .5, INK)])
    elif state == 'sleep':
        for _, x in seen:
            r.extend([(x, ey + 2, .5, .5, INK), (x + .5, ey + 2.5, 2, .5, INK), (x + 2.5, ey + 2, .5, .5, INK)])
        r.append((14.5, 19 + b, 1, .5, INK))
    elif state in ('picked', 'oops'):
        for _, x in seen:
            eye(x, ey - .5, 3.5)
        r.append((14.5, 18.5 + b, 1, 1.5 if state == 'picked' else 1, INK))
    else:
        if p['yawn'] == 2 or (state in ('idle', 'walk', 'work', 'wave', 'hello', 'greet') and f in (20, 21)):
            for _, x in seen:
                r.append((x, ey + 2.5, 3, .5, INK))
        elif tired:  # heavy half-closed lids
            for _, x in seen:
                r.extend([(x, ey + 2, 3, .5, INK), (x + .5, ey + 2.5, 2, 1.5, INK)])
        else:
            for _, x in seen:
                eye(x, ey)
        if p['yawn'] == 1:
            r.append((14, 18.5 + b, 2, 1, INK))
        elif p['yawn'] == 2:
            r.extend([(14, 18 + b, 2, 2.5, INK), (13.5, 18.5 + b, 3, 1.5, INK), (14.5, 19.5 + b, 1, .5, TONGUE)])
        elif tired:
            r.append((14, 19 + b, 2, .5, INK))
        else:
            smile()
    return r


def _sweat(f, b):
    """Tired: one drop sliding down each temple."""
    r = []
    for x, off in ((8, 0), (21, 12)):
        y = 11 + b + ((f + off) % FRAMES) // 4 * .5
        r += _edge([(x, y, .5, .5, TEAR), (x - .25, y + .5, 1, 1, TEAR)], '#3f7fc0', .25)
    return r


def puff(t):
    """The outfit change: a soft cloud that swells and shrinks, then a few sparkles. t is 0 to 1.1 seconds."""
    out = []
    k = math.sin(math.pi * min(t / .75, 1.0))
    if k > .05:
        blobs = ((0, 0, 8), (-6, 2, 5.5), (6, 1.5, 5.5), (-3, -4.5, 5), (3.5, -4, 5), (0, 4.5, 5))
        cloud = []
        for dx, dy, rad in blobs:
            r = round(rad * k * 2) / 2
            x, y = 15 + round(dx * k * 2) / 2, 16 + round(dy * k * 2) / 2
            cloud += [(x - r, y - r * .5, 2 * r, r, WHITE), (x - r * .5, y - r, r, 2 * r, WHITE), (x - r * .75, y - r * .75, r * 1.5, r * 1.5, WHITE)]
        out += _edge(cloud, '#b9c2d6')
    if t > .4:
        grow = min(1.0, (t - .4) / .7)
        for i in range(6):
            a = i * math.tau / 6 + t * 3
            x, y = 15 + math.cos(a) * (7 + 6 * grow), 13 + math.sin(a) * (6 + 6 * grow)
            col = ('#ffd24a', '#ff9fc0', '#9fe0ff')[i % 3]
            out += _edge([(x - .25, y - 1.25, .5, 2.5, col), (x - 1.25, y - .25, 2.5, .5, col)], INK, .25)
    return out


# ---------------------------------------------------------------- symbols for a state
def _symbols(outfit, state, f, p, dots, hearts):
    top = HEAD_TOP.get(outfit, 10) + p['bob']
    g = []
    if state == 'greet':
        cy = top - 4
        x, y = (15, cy) if cy >= -1.5 else (28, 1)
        g.append((x, y + (0 if f % 12 < 6 else .5), symbol('heart', 1.2)))
    elif state == 'petted' or hearts:
        for k, x in enumerate((7, 15, 23)):
            t = (f + k * 8) % FRAMES
            g.append((x, max(-2.5, min(9, top) - 1 - t * .3), symbol('heart')))
    elif state == 'joy':
        for k, x in enumerate((6, 15, 24)):
            t = (f + k * 8) % FRAMES
            g.append((x, max(-2.5, min(9, top) - 1 - t * .35), symbol('star')))
    elif state == 'stretch':  # time for a coffee break
        cy = top - 4
        x, y = (15, cy) if cy >= -1.5 else (27, 2)
        g.append((x, y, _cup(f)))
    elif state == 'angry':
        g.append((24, max(-2, min(9, top) - 1.5), symbol('anger', 1 if f % 12 < 6 else 1.2)))
        if f % 12 < 8:
            lift = (f % 12) // 2 * .5
            g.append((6 - lift, max(-3, min(9, top) - 1 - lift * 2), symbol('steam')))
    elif state == 'wave':
        bounce = 0 if f % 12 < 6 else .5
        cy = top - 4.5
        x, y = (15, cy) if cy >= -1.5 else (28, 1)  # tall hats: beside, above the raised claw
        g.append((x, y + bounce, symbol('?')))
    elif state == 'happy':
        for k, x in enumerate((8, 23)):
            t = (f + k * 12) % FRAMES
            g.append((x, max(-2.5, min(9, top) - 1 - t * .35), symbol('heart')))
    elif state == 'dizzy':
        for k in range(3):
            a = f / FRAMES * math.tau + k * math.tau / 3
            g.append((15 + round(math.cos(a) * 20) / 2, max(.5, top - 3) + round(math.sin(a) * 6) / 2, symbol('star')))
    elif state == 'sleep':
        g.append((24.5, 8 - (f % FRAMES) * .2, symbol('z', .7)))
        if f >= 8:
            g.append((27.5, 3.5 - (f - 8) * .2, symbol('z', 1)))
    elif state == 'work':
        g.append((15, max(-3, top - 3.5), symbol('dots', step=f // 4)))
    elif state == 'oops':
        cy = top - 4.5
        x, y = (15, cy) if cy >= -1.5 else (27, 3)
        g.append((x, y, symbol('!')))
    if dots and not g and state not in ('picked', 'collapsed', 'sleep'):  # busy while walking, looking tired ...
        g.append((15, max(-3, top - 3.5), symbol('dots', step=f // 4)))
    return g


# ---------------------------------------------------------------- public
def window(surf, pad=.8, top_pad=6):
    """(x0, y0, x1, y1) of the pet window in the units rects() returns. Defaults: 5 px per unit, the tightest."""
    if surf == 'ceil':
        return -pad, -pad, SPR_W + pad, SPR_H + top_pad
    if surf == 'left':
        return -pad, -pad, SPR_H + top_pad, SPR_W + pad
    if surf == 'right':
        return -top_pad, -pad, SPR_H + pad, SPR_W + pad
    return -pad, -top_pad, SPR_W + pad, SPR_H + pad


def _bbox(g):
    return (min(r[0] for r in g), min(r[1] for r in g), max(r[0] + r[2] for r in g), max(r[1] + r[3] for r in g))


def layers(outfit, state, frame, item=None, gaze=0, dots=False, tired=False, hearts=False):
    """(body rects, [(cx, cy, upright rects), ...]) for one frame, facing right on the floor.
    gaze: -1, 0 or 1 shifts the eyes (for following the mouse). dots, tired and hearts add to any state."""
    f = frame % FRAMES
    p = pose(state, f)
    gaze = max(-1, min(1, gaze or p['gaze']))
    bob = p['bob']
    if tired and state == 'walk':
        p['left'] = p['right'] = -1
    elif tired and state in ('idle', 'look', 'work'):
        p['left'], p['right'] = p['left'] - 1, p['right'] - 1
    clothes, head, prop = outfit_parts(outfit, f)
    ox, oy = p['ox'], p['oy']
    r = _body(p, f)
    r += _shift(clothes, 0, bob)
    r += _face(outfit, state, f, p, gaze, tired)
    r += _shift(head, 0, bob)
    r += _shift(prop, 0, bob - p['left'])
    if state == 'sad' and f < 14:
        r.append((10.5 + gaze, 17.5 + bob + f * .3, 1, 1, TEAR))
        r.append((10.5 + gaze, 17 + bob + f * .3, .5, .5, TEAR))
    if tired and state != 'collapsed':
        r += _sweat(f, bob)
    glyphs = _symbols(outfit, state, f, p, dots, hearts)
    if item and state not in NO_ITEM:
        dy = bob - p['right']
        if item == 'lens':
            r += _shift(_lens(f), 0, dy)
        elif item == 'hammer':
            r += _shift(_hammer(f), 0, dy)
        elif item == 'term':
            glyphs.append((26.5, 10.5 + dy, _term(f)))
        elif item == 'cup':
            glyphs.append((27, 11 + dy, _cup(f)))
    return _shift(r, ox, oy), [(cx + (ox if state != 'dizzy' else 0), cy + oy, g) for cx, cy, g in glyphs]


def _turn_point(x, y, surf):
    if surf == 'ceil':
        return x, SPR_H - y
    if surf == 'left':
        return SPR_H - y, x
    if surf == 'right':
        return y, x
    return x, y


def parts(outfit, state, frame, item=None, gaze=0, surf='floor', dirn=1, dots=False, tired=False, hearts=False, puff_t=None, hidden=False):
    """(body, upright): two lists of (x, y, w, h, colour), oriented for the surface. gaze is in screen direction.
    puff_t adds the outfit-change cloud (seconds since it began); hidden leaves the crab out while the cloud covers it."""
    body, glyphs = ([], []) if hidden else layers(outfit, state, frame, item, gaze * (1 if dirn >= 0 else -1), dots, tired, hearts)

    def turn(rs):
        out = []
        for x, y, w, h, c in rs:
            if dirn < 0:
                x = SPR_W - x - w
            x0, y0 = _turn_point(x, y, surf)
            x1, y1 = _turn_point(x + w, y + h, surf)
            out.append((min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), c))
        return out

    upright = []
    for cx, cy, g in glyphs:
        if dirn < 0:
            cx = SPR_W - cx
        cx, cy = _turn_point(cx, cy, surf)
        x0, y0, x1, y1 = _bbox(g)
        if surf in ('left', 'right') and x1 - x0 > 2 * (y1 - y0):  # the working dots: stack them on a wall
            g = [(y, x, h, w, c) for x, y, w, h, c in g]
            x0, y0, x1, y1 = _bbox(g)
        left, top, right, bottom = window(surf)  # an upright glyph must never leave the pet window
        cx = min(max(cx, left - x0), right - x1)
        cy = min(max(cy, top - y0), bottom - y1)
        upright += _shift(g, cx, cy)
    if puff_t is not None:
        upright += turn(puff(puff_t))
    return turn(body), upright


def rects(outfit, state, frame, item=None, gaze=0, surf='floor', dirn=1, **more):
    """parts() as one flat list, in drawing order."""
    body, upright = parts(outfit, state, frame, item, gaze, surf, dirn, **more)
    return body + upright
