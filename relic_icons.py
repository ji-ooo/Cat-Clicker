# relic_icons.py
# 비밀 유물 도트 아이콘 (12x12). 유물 도감 카드 등에서 작은 캔버스에 그려 쓴다.
import tkinter as tk

RELIC_ICON_SIZE = 12

# 문자 하나 = 도트 하나. "." 은 투명
RELIC_ICONS = {
    "golden_bell": ([
        ".....OO.....",
        "....OYYO....",
        "...OYWYYO...",
        "...OYWYYO...",
        "..OYWYYYYO..",
        "..OYYYYYYO..",
        ".OYYYYYYYYO.",
        ".OOOOOOOOOO.",
        "..ORRRRRRO..",
        "...OOKKOO...",
        ".....KK.....",
        "............",
    ], {"O": "#7A5200", "Y": "#FFC93C", "W": "#FFF3BF", "R": "#E03131", "K": "#5C3B00"}),

    "shadow_cloak": ([
        "....OOOO....",
        "...OPPPPO...",
        "..OPPKKPPO..",
        "..OPKKKKPO..",
        ".OPPKKKKPPO.",
        ".OPPPYYPPPO.",
        "OPPPPPPPPPPO",
        "OPPLPPPPLPPO",
        "OPPPPPPPPPPO",
        "OPLPPPPPPLPO",
        "OPPPPOOPPPPO",
        "OOOOO..OOOOO",
    ], {"O": "#1A1030", "P": "#4B2E83", "K": "#120A20", "L": "#6C4AB6", "Y": "#FFD43B"}),

    "velvet_glove": ([
        "...O.O.O....",
        "..OROROR O..".replace(" ", "."),
        "..ORORORORO.",
        "..ORORORORO.",
        "..ORRRRRRRO.",
        "OOORRRRRRRO.",
        "ORRRRRRRRRO.",
        ".ORRRRRRRRO.",
        "..ORRRRRRO..",
        "..OGGGGGGO..",
        "..OGGGGGGO..",
        "..OOOOOOOO..",
    ], {"O": "#4A0D1E", "R": "#C2255C", "G": "#FFD43B"}),

    "lucky_coin": ([
        "....OOOO....",
        "..OOYYYYOO..",
        ".OYYYYYYYYO.",
        ".OYYYWYYYYO.",
        "OYYYWWWYYYYO",
        "OYYWWWWWYYYO",
        "OYYYWWWYYYDO",
        "OYYYWYWYYYDO",
        ".OYYYYYYYDO.",
        ".OYYYYYYDDO.",
        "..OODDDDOO..",
        "....OOOO....",
    ], {"O": "#7A5200", "Y": "#FFC93C", "W": "#FFF3BF", "D": "#E8A400"}),

    "compass_relic": ([
        "....OOOO....",
        "..OOBBBBOO..",
        ".OBWWWWWWBO.",
        ".OWWWRWWWWO.",
        "OBWWWRRWWWBO",
        "OBWWWRKWWWBO",
        "OBWWWKLWWWBO",
        "OBWWWWLLWWBO",
        ".OWWWWLWWWO.",
        ".OBWWWWWWBO.",
        "..OOBBBBOO..",
        "....OOOO....",
    ], {"O": "#5C3B00", "B": "#C08A3E", "W": "#F8F1E3", "R": "#E03131", "L": "#4D6B8A", "K": "#222222"}),

    "chronos_sand": ([
        ".OOOOOOOOOO.",
        "..OGGGGGGO..",
        "..OSSSSSSO..",
        "...OSSSSO...",
        "....OSSO....",
        ".....OO.....",
        ".....OO.....",
        "....OGSO....",
        "...OGGSSO...",
        "..OGSSSSSO..",
        "..OGGGGGGO..",
        ".OOOOOOOOOO.",
    ], {"O": "#5C3B00", "G": "#D9E8F5", "S": "#F2C14E"}),

    "catnip_crown": ([
        "............",
        "O....O....O.".ljust(12, "."),
        "OO..OYO..OO.",
        "OYO.OYO.OYO.",
        "OYYOYYYOYYO.",
        "OYYYYYYYYYO.",
        "OYRYYBYYRYO.",
        "OYYYYYYYYYO.",
        "OGGGGGGGGGO.",
        "OLGLGLGLGLO.",
        "OOOOOOOOOOO.",
        "............",
    ], {"O": "#2B5A1F", "Y": "#FFC93C", "R": "#E03131", "B": "#4DABF7", "G": "#51CF66", "L": "#94D82D"}),

    "infinite_churu": ([
        ".....OO.....",
        "....OWWO....",
        "....OOOO....",
        "....OGGO....",
        "....OGGO....",
        "...OGPPGO...",
        "..OGPPPPGO..",
        "..OPPWPPPO..",
        "..OPPPPPPO..",
        "..OPPPPPPO..",
        "...OPPPPO...",
        "....OOOO....",
    ], {"O": "#5F3DC4", "W": "#FFFFFF", "G": "#E9ECEF", "P": "#F783AC"}),
}

LOCKED_COLOR = "#2D3446"


def draw_relic_icon(canvas, relic_id, x=0, y=0, px=3, locked=False):
    """canvas의 (x, y)에 유물 아이콘을 그린다. locked면 실루엣으로."""
    sprite, pal = RELIC_ICONS.get(relic_id, (None, None))
    if not sprite:
        return
    for r, row in enumerate(sprite):
        c, n = 0, len(row)
        while c < n:
            ch = row[c]
            if ch not in pal:
                c += 1
                continue
            color = LOCKED_COLOR if locked else pal[ch]
            end = c
            while end + 1 < n and row[end + 1] in pal and (locked or pal[row[end + 1]] == color):
                end += 1
            canvas.create_rectangle(
                x + c * px, y + r * px, x + (end + 1) * px, y + (r + 1) * px,
                fill=color, outline=""
            )
            c = end + 1


def make_relic_icon_canvas(parent, relic_id, px=3, locked=False, bg="#282E3D"):
    """유물 아이콘이 그려진 작은 캔버스를 만들어 돌려준다."""
    size = RELIC_ICON_SIZE * px
    cv = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0)
    draw_relic_icon(cv, relic_id, 0, 0, px, locked)
    return cv
