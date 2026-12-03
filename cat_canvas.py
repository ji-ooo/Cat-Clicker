import tkinter as tk
from config import STYLE_CATALOG, is_hidden

# 3단계 명암(기본색, 하이라이트, 그림자) 픽셀 팔레트
FURS = {
    "cheese": {"fill": "#F5A65B", "hi": "#FFC98B", "sh": "#D97E36", "out": "#5C2E0E", "stripe": "#C85A17", "patch": "#FFF6E8"},
    "gray":   {"fill": "#B5B8C4", "hi": "#D6D9E2", "sh": "#8E92A0", "out": "#32343D", "stripe": "#6C707D", "patch": "#F4F5F7"},
    "black":  {"fill": "#484952", "hi": "#686A76", "sh": "#313238", "out": "#16161A", "stripe": "#2B2C33", "patch": "#F5F5F5"},
    "white":  {"fill": "#FAF8F2", "hi": "#FFFFFF", "sh": "#E3DED2", "out": "#5E554B", "stripe": "#CFC8BA", "patch": "#F5A65B"},
    "choco":  {"fill": "#946142", "hi": "#B57E5C", "sh": "#70452B", "out": "#2E190D", "stripe": "#59341E", "patch": "#F2DFC8"},
    "cream":  {"fill": "#FBE3B5", "hi": "#FFF2D6", "sh": "#DFC089", "out": "#6E4B2A", "stripe": "#C99A5B", "patch": "#C48347"},
    "blue":   {"fill": "#8FA5BD", "hi": "#B4C7DC", "sh": "#6D839C", "out": "#263342", "stripe": "#526880", "patch": "#EEF3F7"},
    "gold":   {"fill": "#F7C844", "hi": "#FFF099", "sh": "#D49B1A", "out": "#5E3F00", "stripe": "#B8820A", "patch": "#FFF9D6", "shine": True},
}

EYES = {
    "brown": ("#A0522D", "#A0522D"),
    "green": ("#43A047", "#43A047"),
    "blue":  ("#3B82F6", "#3B82F6"),
    "gold":  ("#F59E0B", "#F59E0B"),
    "odd":   ("#3B82F6", "#F59E0B"),
}

BASE_CAT = [
    "...OO.........................OO....",
    "..OFFO.......................OFFO...",
    ".OFFEFO.....................OFEFFO..",
    ".OFFEEFO.....OOOOOOOOOO....OFEEFFO..",
    "OFFEEEFFOOOOOHHHHHHHHHHOOOOFFEEEFFO.",
    "OFFEEFFFFFFFFFFFFFFFFFFFFFFFFEEFFFO.",
    "OFFEFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFO.",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    ".OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO.",
    ".OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO.",
    "..OSFFFFFFFFFFFFFFFFFFFFFFFFFFFFSO..",
    "...OSSSFFFFFFFFFFFFFFFFFFFFFFSSSO...",
    "....OOSSSSFFFFFFFFFFFFFFFFSSSSOO....",
    "......OOOOSSSSSSSSSSSSSSSSOOOO......",
    "..........OOOOOOOOOOOOOOOO..........",
]


class CatCanvas(tk.Canvas):
    PX = 4  # 1도트 = 4x4px
    OFFSET_X = 0
    OFFSET_Y = 45

    DEFAULT_STYLE = {
        "fur": "cheese",
        "pattern": "none",
        "eye": "brown",
        "eye_shape": "normal",
        "blush": True,
        "hat": "none",
        "eyewear": "none",
        "neck": "none",
        "mouth": "none",
        "sticker": "none",
    }

    def __init__(self, parent, **kwargs):
        kwargs.setdefault("width", 300)
        kwargs.setdefault("height", 210)
        kwargs.setdefault("bg", "#FFF8DC")
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, **kwargs)
        self.style = dict(self.DEFAULT_STYLE)
        self.draw_ugly_cat()

    def customize(self, **changes):
        for key, value in changes.items():
            if key == "blush":
                self.style["blush"] = bool(value)
                continue
            if key not in STYLE_CATALOG:
                raise KeyError(f"알 수 없는 꾸미기 항목: {key}")
            if value not in STYLE_CATALOG[key]:
                raise ValueError(f"{key}에 없는 값: {value}")
            self.style[key] = value
        self.draw_ugly_cat()

    def get_style(self):
        return dict(self.style)

    def _px(self, x, y, color):
        s = self.PX
        self.create_rectangle(x * s, y * s, (x + 1) * s, (y + 1) * s,
                              fill=color, outline="")

    def _rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self._px(x, y, color)

    def _blit(self, sprite, ox, oy, pal):
        for r, row in enumerate(sprite):
            for c, ch in enumerate(row):
                if ch in pal:
                    self._px(ox + c, oy + r, pal[ch])

    # ── 메인 그리기 (본체 기준 원점: ox=19, oy=8) ──
    def draw_ugly_cat(self):
        self.delete(tk.ALL)
        fur = FURS[self.style["fur"]]
        ox, oy = 19, 8
        out = fur["out"]

        # 1. 고양이 본체
        self._blit(BASE_CAT, ox, oy, {
            "O": out, "F": fur["fill"],
            "H": fur["hi"], "S": fur["sh"], "E": "#F7A8B8"
        })

        if fur.get("shine"):
            self._blit([".W.", "WWW", ".W."], ox +
                       29, oy + 7, {"W": "#FFFFFF"})
            self._blit(["W.", ".W"], ox + 7, oy + 7, {"W": "#FFF9D6"})

        # 2. 무늬
        self._draw_pattern(fur, ox, oy)

        # 3. 순하고 귀여운 점 눈썹
        self._rect(ox + 7, oy + 8, ox + 8, oy + 8, out)
        self._rect(ox + 27, oy + 8, ox + 28, oy + 8, out)

        # 4. 초롱초롱 왕방울 눈 & 안경
        self._draw_eyes(fur, ox, oy)
        self._draw_eyewear(ox, oy)

        # 5. 수염
        for dy in (0, 3):
            self._rect(ox - 4, oy + 15 + dy, ox - 2, oy + 15 + dy, out)
            self._rect(ox + 37, oy + 15 + dy, ox + 39, oy + 15 + dy, out)

        # 6. 핑크 볼터치
        if self.style["blush"]:
            self._rect(ox + 3, oy + 16, ox + 6, oy + 17, "#FF9EB5")
            self._rect(ox + 29, oy + 16, ox + 32, oy + 17, "#FF9EB5")

        # 7. 코 & 귀여운 ω 입
        self._blit([".OO.", "OPPO"], ox + 16, oy +
                   15, {"O": out, "P": "#FF85A1"})

        if self.style["mouth"] == "tongue":
            self._blit([
                ".OO.",
                "OPPO",
                "OPMO",
                ".OO.",
            ], ox + 16, oy + 18, {"O": "#9E1946", "P": "#FF8FA3", "M": "#D6336C"})

        # 앙증맞은 ω 입매
        self._blit([
            "...OO...",
            "O..OO..O",
            ".OO..OO.",
        ], ox + 14, oy + 17, {"O": out})

        self._draw_mouth_item(fur, ox, oy)
        self._draw_disguise(ox, oy)

        # 8. 스티커, 목 장식, 모자
        self._draw_sticker(ox, oy)
        self._draw_neck(ox, oy)
        self._draw_hat(ox, oy)

        self.move(tk.ALL, self.OFFSET_X, self.OFFSET_Y)

    # ── 무늬 ──────────────────────────────────
    def _draw_pattern(self, fur, ox, oy):
        p = self.style["pattern"]
        if p == "tabby":
            st = fur["stripe"]
            self._blit([
                "O..O..O",
                "OOOOOOO",
                "O..O..O",
            ], ox + 15, oy + 5, {"O": st})
            for dy in (0, 3):
                self._rect(ox + 2, oy + 12 + dy, ox + 4, oy + 12 + dy, st)
                self._rect(ox + 31, oy + 12 + dy, ox + 33, oy + 12 + dy, st)

        elif p == "patch":
            pt = fur["patch"]
            self._blit([
                "..OOOOOO..",
                ".OOOOOOOO.",
                "OOOOOOOOOO",
                "OOOOOOOOOO",
                ".OOOOOOOO.",
                "..OOOOOO..",
            ], ox + 22, oy + 8, {"O": pt})
            self._rect(ox + 7, oy + 6, ox + 10, oy + 7, pt)

        elif p == "tuxedo":
            c = "#FFFFFF" if self.style["fur"] != "white" else "#FFF2E2"
            self._blit([
                ".....OO.....",
                "....OOOO....",
                "..OOOOOOOO..",
                ".OOOOOOOOOO.",
                ".OOOOOOOOOO.",
                "..OOOOOOOO..",
            ], ox + 12, oy + 14, {"O": c})

        elif p == "calico":
            self._blit([
                ".OOOOOO.",
                "OOOOOOOO",
                "OOOOOOOO",
                ".OOOOOO.",
            ], ox + 23, oy + 8, {"O": "#E88D3F"})
            self._rect(ox + 7, oy + 5, ox + 12, oy + 7, "#2E2E36")
            self._rect(ox + 25, oy + 19, ox + 30, oy + 21, "#2E2E36")

        elif p == "point":
            mask = fur["out"] if self.style["fur"] == "black" else "#5C4033"
            self._blit([
                "...OOOOOO...",
                "..OOOOOOOO..",
                ".OOOOOOOOOO.",
                "..OOOOOOOO..",
                "...OOOOOO...",
            ], ox + 12, oy + 14, {"O": mask})

        elif p == "galaxy":
            self._blit([
                "..OOOOOOOOOOOO..",
                "OOOOOOOOOOOOOOOO",
                "OOVVVVVVVVVVVVOO",
                "OOOOOOOOOOOOOOOO",
            ], ox + 10, oy + 4, {"O": "#3B2F8C", "V": "#7A68E8"})
            for dx, dy, col in ((13, 6, "#FFFFFF"), (21, 5, "#FFE066"),
                                (5, 14, "#FFE066"), (30, 14, "#FFFFFF"),
                                (8, 21, "#FFFFFF"), (27, 20, "#FFE066")):
                self._px(ox + dx, oy + dy, col)

    # ── 눈 (흰자 테두리 제거 → 맑고 초롱초롱한 아기 고양이 눈!) ──
    def _draw_eyes(self, fur, ox, oy):
        out = fur["out"]
        c_left, c_right = EYES[self.style["eye"]]
        shape = self.style["eye_shape"]

        if shape == "heart":
            spr = [
                ".OO.OO.",
                "OFFFFFO",
                "OWFFFFO",
                ".OFFFO.",
                "..OFO..",
                "...O...",
            ]
            for dx in (5, 24):
                self._blit(spr, ox + dx, oy + 10,
                           {"O": out, "F": "#FF4D6D", "W": "#FFFFFF"})
            return

        if shape == "dollar":
            spr = [
                ".OOOOO.",
                "OW$O$WO",
                "OW$$$WO",
                "OWO$OWO",
                ".OOOOO.",
            ]
            for dx in (5, 24):
                self._blit(spr, ox + dx, oy + 10,
                           {"O": out, "W": "#FFFFFF", "$": "#2B8A3E"})
            return

        if shape == "dot":
            for dx, col in zip((7, 26), (c_left, c_right)):
                self._rect(ox + dx, oy + 11, ox + dx + 2, oy + 13, col)
                self._px(ox + dx, oy + 11, "#FFFFFF")
            return

        # 맑고 영롱한 왕방울 눈 (검은 동공 + 좌상단 큰 반짝이 + 하단 홍채 빛)
        cute_eye = [
            "..OOO..",
            ".OWWOO.",
            "OWWOOOO",
            "OOOOOOO",
            ".OCCCO.",
            "..OOO..",
        ]
        self._blit(cute_eye, ox + 5, oy + 10,
                   {"O": "#1E1B24", "W": "#FFFFFF", "C": c_left})
        self._blit(cute_eye, ox + 24, oy + 10,
                   {"O": "#1E1B24", "W": "#FFFFFF", "C": c_right})

        if shape == "sparkle":
            # 우하단 보조 반짝이 추가
            for dx in (5, 24):
                self._px(ox + dx + 4, oy + 13, "#FFFFFF")
                self._px(ox + dx + 3, oy + 14, "#FFF9DB")
        elif shape == "sleepy":
            for dx in (5, 24):
                self._blit([
                    "..OOO..",
                    ".OFFFO.",
                    "OOOOOOO",
                ], ox + dx, oy + 10, {"O": out, "F": fur["fill"]})

    # ── 입 장식 ───────────────────────────────
    def _draw_mouth_item(self, fur, ox, oy):
        m = self.style["mouth"]
        out = fur["out"]
        if m == "buck":
            self._blit([
                "OOOOO",
                "OWOWO",
                "OWOWO",
                "OOOOO",
            ], ox + 16, oy + 19, {"O": out, "W": "#FFFFFF"})

        elif m == "fish":
            self._blit([
                "..OOOOOO......OO.",
                ".OFFFFFFOO...OFFO",
                "OFXFFFFFGOO.OFFFO",
                ".OFFFFFFOO...OFFO",
                "..OOOOOO......OO.",
            ], ox + 18, oy + 18, {
                "O": "#2B5876", "F": "#90CAF9", "G": "#64B5F6", "X": "#111111"
            })

        elif m == "churu":
            self._blit([
                ".........OOOOOO",
                ".....OOOOFFFFFF",
                ".OOOOFFFFFFPPPO",
                "OFFFFFFPPPPFFO.",
                "DOOOOOOOOOOOO..",
            ], ox + 18, oy + 18, {
                "O": "#6A5ACD", "F": "#FFFFFF", "P": "#B39DDB", "D": "#E8A87C"
            })
            self._px(ox + 18, oy + 23, "#E8A87C")

        elif m == "mustache":
            self._blit([
                "..OOO...OOO..",
                ".OOOOO.OOOOO.",
                "OO...OOO...OO",
            ], ox + 12, oy + 17, {"O": out})

    # ── 스티커 ────────────────────────────────
    def _draw_sticker(self, ox, oy):
        st = self.style["sticker"]
        if st == "bandaid":
            self._blit([
                "OOOOOO",
                "OFCCFO",
                "OFCCFO",
                "OOOOOO",
            ], ox + 4, oy + 19, {"O": "#B07D4F", "F": "#F3C99B", "C": "#E0A978"})

        elif st == "sweat":
            self._blit([
                "..O..",
                ".OWO.",
                "OWFFO",
                "OFFFO",
                ".OOO.",
            ], ox + 31, oy + 6, {"O": "#2B7BBA", "F": "#90E0EF", "W": "#FFFFFF"})

        elif st == "star":
            self._blit([
                "...O...",
                "..OYO..",
                "OOYYYOO",
                ".OYYYO.",
                ".OY.YO.",
                "O.....O",
            ], ox + 4, oy + 18, {"O": "#D49B1A", "Y": "#FFE066"})

        elif st == "paw":
            self._blit([
                "O.O.O",
                ".OOO.",
                "OOOOO",
                ".OOO.",
            ], ox + 5, oy + 19, {"O": "#FF8FA3"})

        elif st == "darkcircle":
            for dx in (6, 25):
                self._rect(ox + dx, oy + 16, ox + dx + 4, oy + 16, "#7E57C2")

    # ── 안경류 (새 눈 위치 ox+5, ox+24에 맞춤) ───
    def _draw_eyewear(self, ox, oy):
        e = self.style["eyewear"]
        if e == "round":
            f = "#B8860B"
            frame = [
                ".OOOOO.",
                "O.....O",
                "O.....O",
                "O.....O",
                "O.....O",
                ".OOOOO.",
            ]
            self._blit(frame, ox + 5, oy + 10, {"O": f})
            self._blit(frame, ox + 24, oy + 10, {"O": f})
            self._rect(ox + 12, oy + 12, ox + 23, oy + 12, f)
            self._rect(ox + 1, oy + 11, ox + 4, oy + 11, f)
            self._rect(ox + 31, oy + 11, ox + 34, oy + 11, f)

        elif e == "sunglasses":
            lens = [
                "OOOOOOO",
                "OWFFFFO",
                "OFFFFFO",
                "OFFFFFO",
                ".OOOOO.",
            ]
            pal = {"O": "#111116", "F": "#2D2D3A", "W": "#FFFFFF"}
            self._blit(lens, ox + 5, oy + 10, pal)
            self._blit(lens, ox + 24, oy + 10, pal)
            self._rect(ox + 12, oy + 11, ox + 23, oy + 12, "#111116")
            self._rect(ox + 1, oy + 11, ox + 4, oy + 11, "#111116")
            self._rect(ox + 31, oy + 11, ox + 34, oy + 11, "#111116")

        elif e == "heart":
            hf = [
                ".OO.OO.",
                "OWFFFFO",
                "OFFFFFO",
                ".OFFFO.",
                "..OFO..",
                "...O...",
            ]
            pal = {"O": "#9E1936", "F": "#FF4D6D", "W": "#FFFFFF"}
            self._blit(hf, ox + 5, oy + 10, pal)
            self._blit(hf, ox + 24, oy + 10, pal)
            self._rect(ox + 12, oy + 12, ox + 23, oy + 12, "#9E1936")

        elif e == "monocle":
            f = "#B8860B"
            self._blit([
                ".OOOOO.",
                "O.....O",
                "O.....O",
                "O.....O",
                "O.....O",
                ".OOOOO.",
            ], ox + 24, oy + 10, {"O": f})
            for dy in (0, 2, 4, 6):
                self._px(ox + 31, oy + 15 + dy, f)

        elif e == "eyepatch":
            s = "#1A1A1F"
            self._rect(ox + 1, oy + 10, ox + 5, oy + 10, s)
            self._rect(ox + 12, oy + 9, ox + 32, oy + 8, s)
            self._blit([
                ".OOOOO.",
                "OWFFFFO",
                "OFFFFFO",
                "OFFFFFO",
                ".OOOOO.",
            ], ox + 5, oy + 10, {"O": s, "F": "#2B2B33", "W": "#555566"})

    def _draw_disguise(self, ox, oy):
        if self.style["eyewear"] != "disguise":
            return
        b = "#141418"
        frame = [
            "OOOOOOO",
            "O.....O",
            "O.....O",
            "O.....O",
            "OOOOOOO",
        ]
        self._blit(frame, ox + 5, oy + 10, {"O": b})
        self._blit(frame, ox + 24, oy + 10, {"O": b})
        self._rect(ox + 12, oy + 12, ox + 23, oy + 13, b)
        self._rect(ox + 5, oy + 8, ox + 11, oy + 9, b)
        self._rect(ox + 24, oy + 8, ox + 30, oy + 9, b)
        self._blit([".OO.", "OFFO", "OFFO", ".OO."], ox + 16,
                   oy + 13, {"O": "#A66A53", "F": "#F2B8A0"})
        self._blit([
            "..OOOOOOO..",
            ".OOOOOOOOO.",
            "OO.......OO",
        ], ox + 13, oy + 17, {"O": b})

    # ── 목 장식 (턱 아래: oy+24 근처) ─────────
    def _draw_neck(self, ox, oy):
        n = self.style["neck"]
        if n == "bell":
            self._rect(ox + 8, oy + 24, ox + 27, oy + 25, "#D62828")
            self._blit([
                ".OOO.",
                "OWYYO",
                "OYYYO",
                "OYOYO",
                ".OOO.",
            ], ox + 16, oy + 24, {"O": "#9C6B08", "Y": "#FFD60A", "W": "#FFFFFF"})

        elif n == "bowtie":
            self._blit([
                "OO.......OO",
                "OWOO...OOWO",
                "OOOOOOOOOOO",
                "OWOO...OOWO",
                "OO.......OO",
            ], ox + 13, oy + 23, {"O": "#3B5BDB", "W": "#FFFFFF"})

        elif n == "scarf":
            self._rect(ox + 6, oy + 23, ox + 29, oy + 25, "#D62828")
            for x in range(ox + 8, ox + 28, 4):
                self._px(x, oy + 24, "#FFCCD5")
            self._blit([
                "OOOOO",
                "OFFFO",
                "OPPPO",
                "OFFFO",
                "OPPPO",
                "O.O.O",
            ], ox + 22, oy + 26, {"O": "#9B1D20", "F": "#D62828", "P": "#FFCCD5"})

        elif n == "pearl":
            for x in range(ox + 7, ox + 29, 3):
                self._blit(["OO", "WO"], x, oy + 24,
                           {"O": "#D4CBB8", "W": "#FFFFFF"})
            self._blit([".OO.", "OWPO", ".OO."], ox + 16, oy +
                       25, {"O": "#C996A8", "P": "#FFF0F5"})

        elif n == "bib":
            self._blit([
                "OOOOOOOOOOOO",
                ".OOWWWWWWWOO",
                "..OOWWPPWWOO",
                "...OOWPPWOO.",
                "....OOOOOO..",
            ], ox + 12, oy + 23, {"O": "#D67A96", "W": "#FFFFFF", "P": "#FF8FA3"})

        elif n == "tie":
            self._blit([
                ".OOO.",
                ".OFO.",
                "OFFFO",
                "OFPFO",
                "OFFFO",
                ".OFO.",
                "..O..",
            ], ox + 16, oy + 24, {"O": "#781D19", "F": "#C92A2A", "P": "#FFA8A8"})

        elif n == "iou":
            self._px(ox + 13, oy + 24, "#7F4F24")
            self._px(ox + 22, oy + 24, "#7F4F24")
            self._rect(ox + 11, oy + 25, ox + 24, oy + 30, "#7F4F24")
            self._rect(ox + 12, oy + 26, ox + 23, oy + 29, "#F8EDEB")
            self.create_text((ox + 18) * self.PX, (oy + 28) * self.PX,
                             text="빚냥", font=("Malgun Gothic", 8, "bold"), fill="#A4161A")

        elif n == "medal":
            self._blit([
                "BB.....RR",
                ".BB...RR.",
                "..BBRRR..",
            ], ox + 14, oy + 23, {"B": "#2B6CB0", "R": "#D62828"})
            self._blit([
                ".OOO.",
                "OWYYO",
                "OYWYO",
                "OYYYO",
                ".OOO.",
            ], ox + 16, oy + 26, {"O": "#9C6B08", "Y": "#FFD60A", "W": "#FFFFFF"})

    # ── 모자 ──────────────────────────────────
    def _draw_hat(self, ox, oy):
        h = self.style["hat"]
        if h == "party":
            self._blit([
                "......YY......",
                ".....OYYO.....",
                ".....OFFO.....",
                "....OBFFFO....",
                "....OFFFYO....",
                "...OYFFFFBO...",
                "..OFFFFFFFFO..",
                ".OOOOOOOOOOOO.",
            ], ox + 11, oy - 4, {"O": "#A61E4D", "F": "#FF8FA3", "Y": "#FFE066", "B": "#74C0FC"})

        elif h == "crown":
            self._blit([
                "O......OO......O",
                "OO....OOOO....OO",
                "OFO..OFFFFO..OFO",
                "OFFOOFFFFFFOOFFO",
                "OFFRFFFBFFFGGFFO",
                "OOOOOOOOOOOOOOOO",
            ], ox + 10, oy - 2, {
                "O": "#9C6B08", "F": "#FFD60A",
                "R": "#E03131", "B": "#1C7ED6", "G": "#2F9E44"
            })

        elif h == "beanie":
            self._blit([
                "......OOOO......",
                ".....OWWWWO.....",
                "...OOOOOOOOOO...",
                "..OFFFFFFFFFFO..",
                ".OFFFFFFFFFFFFO.",
                "BBBBBBBBBBBBBBBB",
                "BWBWBWBWBWBWBWBW",
                "BBBBBBBBBBBBBBBB",
            ], ox + 10, oy - 3, {"O": "#1C7ED6", "F": "#4DABF7", "B": "#1864AB", "W": "#FFFFFF"})

        elif h == "ribbon":
            self._blit([
                "OO.......OO",
                "OWOO...OOWO",
                "OOOOOOOOOOO",
                "OWOO...OOWO",
                "OO.......OO",
            ], ox + 25, oy + 1, {"O": "#E64980", "W": "#FFFFFF"})

        elif h == "flower":
            self._blit([
                "..PP..",
                ".PWWP.",
                "PPYYPP",
                ".PWWP.",
                "..PP..",
            ], ox + 5, oy + 1, {"P": "#F06595", "W": "#FFF0F6", "Y": "#FFD43B"})
            self._rect(ox + 10, oy + 5, ox + 12, oy + 6, "#5C940D")

        elif h == "sprout":
            self._blit([
                ".LLL.....LLL.",
                "LLLLL...LLLLL",
                ".LLL.SSS.LLL.",
                "......S......",
                "......S......",
                "......S......",
            ], ox + 12, oy - 2, {"L": "#82C91E", "S": "#5C940D"})

        elif h == "frog":
            self._blit([
                "..OOOO.....OOOO..",
                ".OWWWWO...OWWWWO.",
                ".OWBBWO...OWBBWO.",
                ".OFFFFOOOOOFFFFO.",
                "OFFFFFFFFFFFFFFFO",
                "OFFPFFFOOOFFFPFFO",
                "OOOOOOOOOOOOOOOOO",
            ], ox + 10, oy - 2, {
                "O": "#2B8A3E", "F": "#69DB7C", "W": "#FFFFFF", "B": "#111111", "P": "#FFA8A8"
            })

        elif h == "halo":
            self._blit([
                "..OOOOOOOOOOOO..",
                "OOYYYYYYYYYYYYOO",
                "..OOOOOOOOOOOO..",
            ], ox + 10, oy - 5, {"O": "#D99B00", "Y": "#FFF3BF"})
            self._px(ox + 27, oy - 5, "#FFFFFF")

        elif h == "ninja":
            self._rect(ox + 7, oy + 5, ox + 28, oy + 7, "#2B3A4A")
            self._blit([
                "OOOOOOOO",
                "OSSSSSSO",
                "OOOOOOOO",
            ], ox + 14, oy + 5, {"O": "#6C7A89", "S": "#CFD8DC"})
            self._blit([
                "...OOO",
                "OOO...",
                "...OOO",
            ], ox + 29, oy + 5, {"O": "#2B3A4A"})

        elif h == "nightcap":
            self._blit([
                "....OOOOOOOO........",
                "..OOFFFFFFFFOO......",
                ".OFFFFWFFFFFFFO.....",
                "OFFFFFFFFWFFFFFO....",
                "BBBBBBBBBBBBBBBB.YY.",
                "BBBBBBBBBBBBBBBBYYYY",
                "BBBBBBBBBBBBBBBB.YY.",
            ], ox + 10, oy - 2, {
                "O": "#4C6EF5", "F": "#748FFC", "W": "#FFFFFF", "B": "#EDF2FF", "Y": "#FFE066"
            })

        elif h == "headphones":
            self._rect(ox + 5, oy - 1, ox + 30, oy + 0, "#343A40")
            self._rect(ox + 3, oy + 1, ox + 4, oy + 8, "#343A40")
            self._rect(ox + 31, oy + 1, ox + 32, oy + 8, "#343A40")
            pad = [
                "OOOO",
                "OPFO",
                "OPFO",
                "OPFO",
                "OPFO",
                "OOOO",
            ]
            pal = {"O": "#212529", "P": "#F06595", "F": "#FF8787"}
            self._blit(pad, ox + 0, oy + 8, pal)
            self._blit(pad, ox + 32, oy + 8, pal)

    # ── 애니메이션 ────────────────────────────
    def bounce_animation(self):
        self.move(tk.ALL, 0, -4)
        self.after(50, lambda: self.move(tk.ALL, 0, 4))

    def play_secret_reveal_animation(self, on_complete=None):
        """최종 환생 시 '고양이 천국' 대신 '말랑 비밀 아지트' 발견 반전 연출"""
        orig_bg = self.cget("bg")
        steps = [
            (0,   "#FFF8DC", "✨ 고양이 천국으로 승천 중...", "#8A2BE2"),
            (350, "#111118", "⚡ [경고] 비인가 통신 신호 감지!", "#FF3B5C"),
            (500, "#FF2A55", "⚡ SYSTEM OVERRIDE...", "#FFFFFF"),
            (650, "#141824", "📡 암호 해독: [비밀 아지트 좌표]", "#00F5D4"),
            (1100, "#1A1F2E", "🌙 말랑 비밀 아지트 스카우트 완료!", "#FFD700"),
        ]

        def _render_frame(bg_col, msg, fg_col, jitter_x=0):
            self.configure(bg=bg_col)
            self.delete("fx")
            if jitter_x:
                self.move(tk.ALL, jitter_x, 0)
            for y in range(10, 210, 14):
                self.create_line(0, y, 300, y, fill="#252B3B", tags="fx")
            self.create_rectangle(
                18, 82, 282, 128, fill="#0D1017", outline=fg_col, width=2, tags="fx"
            )
            self.create_text(
                150, 105, text=msg, font=("Malgun Gothic", 10, "bold"),
                fill=fg_col, tags="fx"
            )

        for idx, (delay, bg_c, text_msg, fg_c) in enumerate(steps):
            jx = (-6 if idx % 2 == 1 else 6) if 1 <= idx <= 3 else 0
            self.after(delay, lambda b=bg_c, m=text_msg,
                       f=fg_c, j=jx: _render_frame(b, m, f, j))

        def _finish():
            self.delete("fx")
            self.configure(bg=orig_bg)
            self.draw_ugly_cat()
            if on_complete:
                on_complete()

        self.after(1900, _finish)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("도트 고양이 꾸미기")
    root.configure(bg="#FFF8DC")

    cat = CatCanvas(root)
    cat.pack(padx=10, pady=10)
    cat.bind("<Button-1>", lambda e: cat.bounce_animation())

    panel = tk.Frame(root, bg="#FFF8DC")
    panel.pack(padx=10, pady=(0, 10))

    def add_choice(row, title, key):
        items = STYLE_CATALOG[key]
        names = {k: ("★ " if is_hidden(key, k) else "") +
                 v[0] for k, v in items.items()}
        reverse = {v: k for k, v in names.items()}
        var = tk.StringVar(value=names[cat.style[key]])
        tk.Label(panel, text=title, bg="#FFF8DC").grid(
            row=row, column=0, sticky="e", padx=4)
        menu = tk.OptionMenu(panel, var, *names.values(),
                             command=lambda v: cat.customize(**{key: reverse[v]}))
        menu.config(width=10)
        menu.grid(row=row, column=1, sticky="w", pady=1)

    labels = [("털색", "fur"), ("무늬", "pattern"), ("눈색", "eye"), ("눈모양", "eye_shape"),
              ("머리", "hat"), ("안경", "eyewear"), ("입", "mouth"), ("스티커", "sticker"), ("목", "neck")]
    for idx, (title, key) in enumerate(labels):
        add_choice(idx, title, key)

    blush = tk.BooleanVar(value=True)
    tk.Checkbutton(panel, text="볼터치", variable=blush, bg="#FFF8DC",
                   command=lambda: cat.customize(blush=blush.get())).grid(row=9, column=1, sticky="w")
    root.mainloop()
import tkinter as tk
from config import STYLE_CATALOG, is_hidden

# 3단계 명암(기본색, 하이라이트, 그림자) 픽셀 팔레트
FURS = {
    "cheese": {"fill": "#F5A65B", "hi": "#FFC98B", "sh": "#D97E36", "out": "#5C2E0E", "stripe": "#C85A17", "patch": "#FFF6E8"},
    "gray":   {"fill": "#B5B8C4", "hi": "#D6D9E2", "sh": "#8E92A0", "out": "#32343D", "stripe": "#6C707D", "patch": "#F4F5F7"},
    "black":  {"fill": "#484952", "hi": "#686A76", "sh": "#313238", "out": "#16161A", "stripe": "#2B2C33", "patch": "#F5F5F5"},
    "white":  {"fill": "#FAF8F2", "hi": "#FFFFFF", "sh": "#E3DED2", "out": "#5E554B", "stripe": "#CFC8BA", "patch": "#F5A65B"},
    "choco":  {"fill": "#946142", "hi": "#B57E5C", "sh": "#70452B", "out": "#2E190D", "stripe": "#59341E", "patch": "#F2DFC8"},
    "cream":  {"fill": "#FBE3B5", "hi": "#FFF2D6", "sh": "#DFC089", "out": "#6E4B2A", "stripe": "#C99A5B", "patch": "#C48347"},
    "blue":   {"fill": "#8FA5BD", "hi": "#B4C7DC", "sh": "#6D839C", "out": "#263342", "stripe": "#526880", "patch": "#EEF3F7"},
    "gold":   {"fill": "#F7C844", "hi": "#FFF099", "sh": "#D49B1A", "out": "#5E3F00", "stripe": "#B8820A", "patch": "#FFF9D6", "shine": True},
}

EYES = {
    "brown": ("#A0522D", "#A0522D"),
    "green": ("#43A047", "#43A047"),
    "blue":  ("#3B82F6", "#3B82F6"),
    "gold":  ("#F59E0B", "#F59E0B"),
    "odd":   ("#3B82F6", "#F59E0B"),
}

BASE_CAT = [
    "...OO.........................OO....",
    "..OFFO.......................OFFO...",
    ".OFFEFO.....................OFEFFO..",
    ".OFFEEFO.....OOOOOOOOOO....OFEEFFO..",
    "OFFEEEFFOOOOOHHHHHHHHHHOOOOFFEEEFFO.",
    "OFFEEFFFFFFFFFFFFFFFFFFFFFFFFEEFFFO.",
    "OFFEFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFO.",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    "OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO",
    ".OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO.",
    ".OFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFO.",
    "..OSFFFFFFFFFFFFFFFFFFFFFFFFFFFFSO..",
    "...OSSSFFFFFFFFFFFFFFFFFFFFFFSSSO...",
    "....OOSSSSFFFFFFFFFFFFFFFFSSSSOO....",
    "......OOOOSSSSSSSSSSSSSSSSOOOO......",
    "..........OOOOOOOOOOOOOOOO..........",
]


class CatCanvas(tk.Canvas):
    PX = 4  # 1도트 = 4x4px
    OFFSET_X = 0
    OFFSET_Y = 45

    DEFAULT_STYLE = {
        "fur": "cheese",
        "pattern": "none",
        "eye": "brown",
        "eye_shape": "normal",
        "blush": True,
        "hat": "none",
        "eyewear": "none",
        "neck": "none",
        "mouth": "none",
        "sticker": "none",
    }

    def __init__(self, parent, **kwargs):
        kwargs.setdefault("width", 300)
        kwargs.setdefault("height", 210)
        kwargs.setdefault("bg", "#FFF8DC")
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, **kwargs)
        self.style = dict(self.DEFAULT_STYLE)
        self.draw_ugly_cat()

    def customize(self, **changes):
        for key, value in changes.items():
            if key == "blush":
                self.style["blush"] = bool(value)
                continue
            if key not in STYLE_CATALOG:
                raise KeyError(f"알 수 없는 꾸미기 항목: {key}")
            if value not in STYLE_CATALOG[key]:
                raise ValueError(f"{key}에 없는 값: {value}")
            self.style[key] = value
        self.draw_ugly_cat()

    def get_style(self):
        return dict(self.style)

    def _px(self, x, y, color):
        s = self.PX
        self.create_rectangle(x * s, y * s, (x + 1) * s, (y + 1) * s,
                              fill=color, outline="")

    def _rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self._px(x, y, color)

    def _blit(self, sprite, ox, oy, pal):
        for r, row in enumerate(sprite):
            for c, ch in enumerate(row):
                if ch in pal:
                    self._px(ox + c, oy + r, pal[ch])

    # ── 메인 그리기 (본체 기준 원점: ox=19, oy=8) ──
    def draw_ugly_cat(self):
        self.delete(tk.ALL)
        fur = FURS[self.style["fur"]]
        ox, oy = 19, 8
        out = fur["out"]

        # 1. 고양이 본체
        self._blit(BASE_CAT, ox, oy, {
            "O": out, "F": fur["fill"],
            "H": fur["hi"], "S": fur["sh"], "E": "#F7A8B8"
        })

        if fur.get("shine"):
            self._blit([".W.", "WWW", ".W."], ox +
                       29, oy + 7, {"W": "#FFFFFF"})
            self._blit(["W.", ".W"], ox + 7, oy + 7, {"W": "#FFF9D6"})

        # 2. 무늬
        self._draw_pattern(fur, ox, oy)

        # 3. 순하고 귀여운 점 눈썹
        self._rect(ox + 7, oy + 8, ox + 8, oy + 8, out)
        self._rect(ox + 27, oy + 8, ox + 28, oy + 8, out)

        # 4. 초롱초롱 왕방울 눈 & 안경
        self._draw_eyes(fur, ox, oy)
        self._draw_eyewear(ox, oy)

        # 5. 수염
        for dy in (0, 3):
            self._rect(ox - 4, oy + 15 + dy, ox - 2, oy + 15 + dy, out)
            self._rect(ox + 37, oy + 15 + dy, ox + 39, oy + 15 + dy, out)

        # 6. 핑크 볼터치
        if self.style["blush"]:
            self._rect(ox + 3, oy + 16, ox + 6, oy + 17, "#FF9EB5")
            self._rect(ox + 29, oy + 16, ox + 32, oy + 17, "#FF9EB5")

        # 7. 코 & 귀여운 ω 입
        self._blit([".OO.", "OPPO"], ox + 16, oy +
                   15, {"O": out, "P": "#FF85A1"})

        if self.style["mouth"] == "tongue":
            self._blit([
                ".OO.",
                "OPPO",
                "OPMO",
                ".OO.",
            ], ox + 16, oy + 18, {"O": "#9E1946", "P": "#FF8FA3", "M": "#D6336C"})

        # 앙증맞은 ω 입매
        self._blit([
            "...OO...",
            "O..OO..O",
            ".OO..OO.",
        ], ox + 14, oy + 17, {"O": out})

        self._draw_mouth_item(fur, ox, oy)
        self._draw_disguise(ox, oy)

        # 8. 스티커, 목 장식, 모자
        self._draw_sticker(ox, oy)
        self._draw_neck(ox, oy)
        self._draw_hat(ox, oy)

        self.move(tk.ALL, self.OFFSET_X, self.OFFSET_Y)

    # ── 무늬 ──────────────────────────────────
    def _draw_pattern(self, fur, ox, oy):
        p = self.style["pattern"]
        if p == "tabby":
            st = fur["stripe"]
            self._blit([
                "O..O..O",
                "OOOOOOO",
                "O..O..O",
            ], ox + 15, oy + 5, {"O": st})
            for dy in (0, 3):
                self._rect(ox + 2, oy + 12 + dy, ox + 4, oy + 12 + dy, st)
                self._rect(ox + 31, oy + 12 + dy, ox + 33, oy + 12 + dy, st)

        elif p == "patch":
            pt = fur["patch"]
            self._blit([
                "..OOOOOO..",
                ".OOOOOOOO.",
                "OOOOOOOOOO",
                "OOOOOOOOOO",
                ".OOOOOOOO.",
                "..OOOOOO..",
            ], ox + 22, oy + 8, {"O": pt})
            self._rect(ox + 7, oy + 6, ox + 10, oy + 7, pt)

        elif p == "tuxedo":
            c = "#FFFFFF" if self.style["fur"] != "white" else "#FFF2E2"
            self._blit([
                ".....OO.....",
                "....OOOO....",
                "..OOOOOOOO..",
                ".OOOOOOOOOO.",
                ".OOOOOOOOOO.",
                "..OOOOOOOO..",
            ], ox + 12, oy + 14, {"O": c})

        elif p == "calico":
            self._blit([
                ".OOOOOO.",
                "OOOOOOOO",
                "OOOOOOOO",
                ".OOOOOO.",
            ], ox + 23, oy + 8, {"O": "#E88D3F"})
            self._rect(ox + 7, oy + 5, ox + 12, oy + 7, "#2E2E36")
            self._rect(ox + 25, oy + 19, ox + 30, oy + 21, "#2E2E36")

        elif p == "point":
            mask = fur["out"] if self.style["fur"] == "black" else "#5C4033"
            self._blit([
                "...OOOOOO...",
                "..OOOOOOOO..",
                ".OOOOOOOOOO.",
                "..OOOOOOOO..",
                "...OOOOOO...",
            ], ox + 12, oy + 14, {"O": mask})

        elif p == "galaxy":
            self._blit([
                "..OOOOOOOOOOOO..",
                "OOOOOOOOOOOOOOOO",
                "OOVVVVVVVVVVVVOO",
                "OOOOOOOOOOOOOOOO",
            ], ox + 10, oy + 4, {"O": "#3B2F8C", "V": "#7A68E8"})
            for dx, dy, col in ((13, 6, "#FFFFFF"), (21, 5, "#FFE066"),
                                (5, 14, "#FFE066"), (30, 14, "#FFFFFF"),
                                (8, 21, "#FFFFFF"), (27, 20, "#FFE066")):
                self._px(ox + dx, oy + dy, col)

    # ── 눈 (흰자 테두리 제거 → 맑고 초롱초롱한 아기 고양이 눈!) ──
    def _draw_eyes(self, fur, ox, oy):
        out = fur["out"]
        c_left, c_right = EYES[self.style["eye"]]
        shape = self.style["eye_shape"]

        if shape == "heart":
            spr = [
                ".OO.OO.",
                "OFFFFFO",
                "OWFFFFO",
                ".OFFFO.",
                "..OFO..",
                "...O...",
            ]
            for dx in (5, 24):
                self._blit(spr, ox + dx, oy + 10,
                           {"O": out, "F": "#FF4D6D", "W": "#FFFFFF"})
            return

        if shape == "dollar":
            spr = [
                ".OOOOO.",
                "OW$O$WO",
                "OW$$$WO",
                "OWO$OWO",
                ".OOOOO.",
            ]
            for dx in (5, 24):
                self._blit(spr, ox + dx, oy + 10,
                           {"O": out, "W": "#FFFFFF", "$": "#2B8A3E"})
            return

        if shape == "dot":
            for dx, col in zip((7, 26), (c_left, c_right)):
                self._rect(ox + dx, oy + 11, ox + dx + 2, oy + 13, col)
                self._px(ox + dx, oy + 11, "#FFFFFF")
            return

        # 맑고 영롱한 왕방울 눈 (검은 동공 + 좌상단 큰 반짝이 + 하단 홍채 빛)
        cute_eye = [
            "..OOO..",
            ".OWWOO.",
            "OWWOOOO",
            "OOOOOOO",
            ".OCCCO.",
            "..OOO..",
        ]
        self._blit(cute_eye, ox + 5, oy + 10,
                   {"O": "#1E1B24", "W": "#FFFFFF", "C": c_left})
        self._blit(cute_eye, ox + 24, oy + 10,
                   {"O": "#1E1B24", "W": "#FFFFFF", "C": c_right})

        if shape == "sparkle":
            # 우하단 보조 반짝이 추가
            for dx in (5, 24):
                self._px(ox + dx + 4, oy + 13, "#FFFFFF")
                self._px(ox + dx + 3, oy + 14, "#FFF9DB")
        elif shape == "sleepy":
            for dx in (5, 24):
                self._blit([
                    "..OOO..",
                    ".OFFFO.",
                    "OOOOOOO",
                ], ox + dx, oy + 10, {"O": out, "F": fur["fill"]})

    # ── 입 장식 ───────────────────────────────
    def _draw_mouth_item(self, fur, ox, oy):
        m = self.style["mouth"]
        out = fur["out"]
        if m == "buck":
            self._blit([
                "OOOOO",
                "OWOWO",
                "OWOWO",
                "OOOOO",
            ], ox + 16, oy + 19, {"O": out, "W": "#FFFFFF"})

        elif m == "fish":
            self._blit([
                "..OOOOOO......OO.",
                ".OFFFFFFOO...OFFO",
                "OFXFFFFFGOO.OFFFO",
                ".OFFFFFFOO...OFFO",
                "..OOOOOO......OO.",
            ], ox + 18, oy + 18, {
                "O": "#2B5876", "F": "#90CAF9", "G": "#64B5F6", "X": "#111111"
            })

        elif m == "churu":
            self._blit([
                ".........OOOOOO",
                ".....OOOOFFFFFF",
                ".OOOOFFFFFFPPPO",
                "OFFFFFFPPPPFFO.",
                "DOOOOOOOOOOOO..",
            ], ox + 18, oy + 18, {
                "O": "#6A5ACD", "F": "#FFFFFF", "P": "#B39DDB", "D": "#E8A87C"
            })
            self._px(ox + 18, oy + 23, "#E8A87C")

        elif m == "mustache":
            self._blit([
                "..OOO...OOO..",
                ".OOOOO.OOOOO.",
                "OO...OOO...OO",
            ], ox + 12, oy + 17, {"O": out})

    # ── 스티커 ────────────────────────────────
    def _draw_sticker(self, ox, oy):
        st = self.style["sticker"]
        if st == "bandaid":
            self._blit([
                "OOOOOO",
                "OFCCFO",
                "OFCCFO",
                "OOOOOO",
            ], ox + 4, oy + 19, {"O": "#B07D4F", "F": "#F3C99B", "C": "#E0A978"})

        elif st == "sweat":
            self._blit([
                "..O..",
                ".OWO.",
                "OWFFO",
                "OFFFO",
                ".OOO.",
            ], ox + 31, oy + 6, {"O": "#2B7BBA", "F": "#90E0EF", "W": "#FFFFFF"})

        elif st == "star":
            self._blit([
                "...O...",
                "..OYO..",
                "OOYYYOO",
                ".OYYYO.",
                ".OY.YO.",
                "O.....O",
            ], ox + 4, oy + 18, {"O": "#D49B1A", "Y": "#FFE066"})

        elif st == "paw":
            self._blit([
                "O.O.O",
                ".OOO.",
                "OOOOO",
                ".OOO.",
            ], ox + 5, oy + 19, {"O": "#FF8FA3"})

        elif st == "darkcircle":
            for dx in (6, 25):
                self._rect(ox + dx, oy + 16, ox + dx + 4, oy + 16, "#7E57C2")

    # ── 안경류 (새 눈 위치 ox+5, ox+24에 맞춤) ───
    def _draw_eyewear(self, ox, oy):
        e = self.style["eyewear"]
        if e == "round":
            f = "#B8860B"
            frame = [
                ".OOOOO.",
                "O.....O",
                "O.....O",
                "O.....O",
                "O.....O",
                ".OOOOO.",
            ]
            self._blit(frame, ox + 5, oy + 10, {"O": f})
            self._blit(frame, ox + 24, oy + 10, {"O": f})
            self._rect(ox + 12, oy + 12, ox + 23, oy + 12, f)
            self._rect(ox + 1, oy + 11, ox + 4, oy + 11, f)
            self._rect(ox + 31, oy + 11, ox + 34, oy + 11, f)

        elif e == "sunglasses":
            lens = [
                "OOOOOOO",
                "OWFFFFO",
                "OFFFFFO",
                "OFFFFFO",
                ".OOOOO.",
            ]
            pal = {"O": "#111116", "F": "#2D2D3A", "W": "#FFFFFF"}
            self._blit(lens, ox + 5, oy + 10, pal)
            self._blit(lens, ox + 24, oy + 10, pal)
            self._rect(ox + 12, oy + 11, ox + 23, oy + 12, "#111116")
            self._rect(ox + 1, oy + 11, ox + 4, oy + 11, "#111116")
            self._rect(ox + 31, oy + 11, ox + 34, oy + 11, "#111116")

        elif e == "heart":
            hf = [
                ".OO.OO.",
                "OWFFFFO",
                "OFFFFFO",
                ".OFFFO.",
                "..OFO..",
                "...O...",
            ]
            pal = {"O": "#9E1936", "F": "#FF4D6D", "W": "#FFFFFF"}
            self._blit(hf, ox + 5, oy + 10, pal)
            self._blit(hf, ox + 24, oy + 10, pal)
            self._rect(ox + 12, oy + 12, ox + 23, oy + 12, "#9E1936")

        elif e == "monocle":
            f = "#B8860B"
            self._blit([
                ".OOOOO.",
                "O.....O",
                "O.....O",
                "O.....O",
                "O.....O",
                ".OOOOO.",
            ], ox + 24, oy + 10, {"O": f})
            for dy in (0, 2, 4, 6):
                self._px(ox + 31, oy + 15 + dy, f)

        elif e == "eyepatch":
            s = "#1A1A1F"
            self._rect(ox + 1, oy + 10, ox + 5, oy + 10, s)
            self._rect(ox + 12, oy + 9, ox + 32, oy + 8, s)
            self._blit([
                ".OOOOO.",
                "OWFFFFO",
                "OFFFFFO",
                "OFFFFFO",
                ".OOOOO.",
            ], ox + 5, oy + 10, {"O": s, "F": "#2B2B33", "W": "#555566"})

    def _draw_disguise(self, ox, oy):
        if self.style["eyewear"] != "disguise":
            return
        b = "#141418"
        frame = [
            "OOOOOOO",
            "O.....O",
            "O.....O",
            "O.....O",
            "OOOOOOO",
        ]
        self._blit(frame, ox + 5, oy + 10, {"O": b})
        self._blit(frame, ox + 24, oy + 10, {"O": b})
        self._rect(ox + 12, oy + 12, ox + 23, oy + 13, b)
        self._rect(ox + 5, oy + 8, ox + 11, oy + 9, b)
        self._rect(ox + 24, oy + 8, ox + 30, oy + 9, b)
        self._blit([".OO.", "OFFO", "OFFO", ".OO."], ox + 16,
                   oy + 13, {"O": "#A66A53", "F": "#F2B8A0"})
        self._blit([
            "..OOOOOOO..",
            ".OOOOOOOOO.",
            "OO.......OO",
        ], ox + 13, oy + 17, {"O": b})

    # ── 목 장식 (턱 아래: oy+24 근처) ─────────
    def _draw_neck(self, ox, oy):
        n = self.style["neck"]
        if n == "bell":
            self._rect(ox + 8, oy + 24, ox + 27, oy + 25, "#D62828")
            self._blit([
                ".OOO.",
                "OWYYO",
                "OYYYO",
                "OYOYO",
                ".OOO.",
            ], ox + 16, oy + 24, {"O": "#9C6B08", "Y": "#FFD60A", "W": "#FFFFFF"})

        elif n == "bowtie":
            self._blit([
                "OO.......OO",
                "OWOO...OOWO",
                "OOOOOOOOOOO",
                "OWOO...OOWO",
                "OO.......OO",
            ], ox + 13, oy + 23, {"O": "#3B5BDB", "W": "#FFFFFF"})

        elif n == "scarf":
            self._rect(ox + 6, oy + 23, ox + 29, oy + 25, "#D62828")
            for x in range(ox + 8, ox + 28, 4):
                self._px(x, oy + 24, "#FFCCD5")
            self._blit([
                "OOOOO",
                "OFFFO",
                "OPPPO",
                "OFFFO",
                "OPPPO",
                "O.O.O",
            ], ox + 22, oy + 26, {"O": "#9B1D20", "F": "#D62828", "P": "#FFCCD5"})

        elif n == "pearl":
            for x in range(ox + 7, ox + 29, 3):
                self._blit(["OO", "WO"], x, oy + 24,
                           {"O": "#D4CBB8", "W": "#FFFFFF"})
            self._blit([".OO.", "OWPO", ".OO."], ox + 16, oy +
                       25, {"O": "#C996A8", "P": "#FFF0F5"})

        elif n == "bib":
            self._blit([
                "OOOOOOOOOOOO",
                ".OOWWWWWWWOO",
                "..OOWWPPWWOO",
                "...OOWPPWOO.",
                "....OOOOOO..",
            ], ox + 12, oy + 23, {"O": "#D67A96", "W": "#FFFFFF", "P": "#FF8FA3"})

        elif n == "tie":
            self._blit([
                ".OOO.",
                ".OFO.",
                "OFFFO",
                "OFPFO",
                "OFFFO",
                ".OFO.",
                "..O..",
            ], ox + 16, oy + 24, {"O": "#781D19", "F": "#C92A2A", "P": "#FFA8A8"})

        elif n == "iou":
            self._px(ox + 13, oy + 24, "#7F4F24")
            self._px(ox + 22, oy + 24, "#7F4F24")
            self._rect(ox + 11, oy + 25, ox + 24, oy + 30, "#7F4F24")
            self._rect(ox + 12, oy + 26, ox + 23, oy + 29, "#F8EDEB")
            self.create_text((ox + 18) * self.PX, (oy + 28) * self.PX,
                             text="빚냥", font=("Malgun Gothic", 8, "bold"), fill="#A4161A")

        elif n == "medal":
            self._blit([
                "BB.....RR",
                ".BB...RR.",
                "..BBRRR..",
            ], ox + 14, oy + 23, {"B": "#2B6CB0", "R": "#D62828"})
            self._blit([
                ".OOO.",
                "OWYYO",
                "OYWYO",
                "OYYYO",
                ".OOO.",
            ], ox + 16, oy + 26, {"O": "#9C6B08", "Y": "#FFD60A", "W": "#FFFFFF"})

    # ── 모자 ──────────────────────────────────
    def _draw_hat(self, ox, oy):
        h = self.style["hat"]
        if h == "party":
            self._blit([
                "......YY......",
                ".....OYYO.....",
                ".....OFFO.....",
                "....OBFFFO....",
                "....OFFFYO....",
                "...OYFFFFBO...",
                "..OFFFFFFFFO..",
                ".OOOOOOOOOOOO.",
            ], ox + 11, oy - 4, {"O": "#A61E4D", "F": "#FF8FA3", "Y": "#FFE066", "B": "#74C0FC"})

        elif h == "crown":
            self._blit([
                "O......OO......O",
                "OO....OOOO....OO",
                "OFO..OFFFFO..OFO",
                "OFFOOFFFFFFOOFFO",
                "OFFRFFFBFFFGGFFO",
                "OOOOOOOOOOOOOOOO",
            ], ox + 10, oy - 2, {
                "O": "#9C6B08", "F": "#FFD60A",
                "R": "#E03131", "B": "#1C7ED6", "G": "#2F9E44"
            })

        elif h == "beanie":
            self._blit([
                "......OOOO......",
                ".....OWWWWO.....",
                "...OOOOOOOOOO...",
                "..OFFFFFFFFFFO..",
                ".OFFFFFFFFFFFFO.",
                "BBBBBBBBBBBBBBBB",
                "BWBWBWBWBWBWBWBW",
                "BBBBBBBBBBBBBBBB",
            ], ox + 10, oy - 3, {"O": "#1C7ED6", "F": "#4DABF7", "B": "#1864AB", "W": "#FFFFFF"})

        elif h == "ribbon":
            self._blit([
                "OO.......OO",
                "OWOO...OOWO",
                "OOOOOOOOOOO",
                "OWOO...OOWO",
                "OO.......OO",
            ], ox + 25, oy + 1, {"O": "#E64980", "W": "#FFFFFF"})

        elif h == "flower":
            self._blit([
                "..PP..",
                ".PWWP.",
                "PPYYPP",
                ".PWWP.",
                "..PP..",
            ], ox + 5, oy + 1, {"P": "#F06595", "W": "#FFF0F6", "Y": "#FFD43B"})
            self._rect(ox + 10, oy + 5, ox + 12, oy + 6, "#5C940D")

        elif h == "sprout":
            self._blit([
                ".LLL.....LLL.",
                "LLLLL...LLLLL",
                ".LLL.SSS.LLL.",
                "......S......",
                "......S......",
                "......S......",
            ], ox + 12, oy - 2, {"L": "#82C91E", "S": "#5C940D"})

        elif h == "frog":
            self._blit([
                "..OOOO.....OOOO..",
                ".OWWWWO...OWWWWO.",
                ".OWBBWO...OWBBWO.",
                ".OFFFFOOOOOFFFFO.",
                "OFFFFFFFFFFFFFFFO",
                "OFFPFFFOOOFFFPFFO",
                "OOOOOOOOOOOOOOOOO",
            ], ox + 10, oy - 2, {
                "O": "#2B8A3E", "F": "#69DB7C", "W": "#FFFFFF", "B": "#111111", "P": "#FFA8A8"
            })

        elif h == "halo":
            self._blit([
                "..OOOOOOOOOOOO..",
                "OOYYYYYYYYYYYYOO",
                "..OOOOOOOOOOOO..",
            ], ox + 10, oy - 5, {"O": "#D99B00", "Y": "#FFF3BF"})
            self._px(ox + 27, oy - 5, "#FFFFFF")

        elif h == "ninja":
            self._rect(ox + 7, oy + 5, ox + 28, oy + 7, "#2B3A4A")
            self._blit([
                "OOOOOOOO",
                "OSSSSSSO",
                "OOOOOOOO",
            ], ox + 14, oy + 5, {"O": "#6C7A89", "S": "#CFD8DC"})
            self._blit([
                "...OOO",
                "OOO...",
                "...OOO",
            ], ox + 29, oy + 5, {"O": "#2B3A4A"})

        elif h == "nightcap":
            self._blit([
                "....OOOOOOOO........",
                "..OOFFFFFFFFOO......",
                ".OFFFFWFFFFFFFO.....",
                "OFFFFFFFFWFFFFFO....",
                "BBBBBBBBBBBBBBBB.YY.",
                "BBBBBBBBBBBBBBBBYYYY",
                "BBBBBBBBBBBBBBBB.YY.",
            ], ox + 10, oy - 2, {
                "O": "#4C6EF5", "F": "#748FFC", "W": "#FFFFFF", "B": "#EDF2FF", "Y": "#FFE066"
            })

        elif h == "headphones":
            self._rect(ox + 5, oy - 1, ox + 30, oy + 0, "#343A40")
            self._rect(ox + 3, oy + 1, ox + 4, oy + 8, "#343A40")
            self._rect(ox + 31, oy + 1, ox + 32, oy + 8, "#343A40")
            pad = [
                "OOOO",
                "OPFO",
                "OPFO",
                "OPFO",
                "OPFO",
                "OOOO",
            ]
            pal = {"O": "#212529", "P": "#F06595", "F": "#FF8787"}
            self._blit(pad, ox + 0, oy + 8, pal)
            self._blit(pad, ox + 32, oy + 8, pal)

    # ── 애니메이션 ────────────────────────────
    def bounce_animation(self):
        self.move(tk.ALL, 0, -4)
        self.after(50, lambda: self.move(tk.ALL, 0, 4))

    def play_secret_reveal_animation(self, on_complete=None):
        """최종 환생 시 '고양이 천국' 대신 '말랑 비밀 아지트' 발견 반전 연출"""
        orig_bg = self.cget("bg")
        steps = [
            (0,   "#FFF8DC", "✨ 고양이 천국으로 승천 중...", "#8A2BE2"),
            (350, "#111118", "⚡ [경고] 비인가 통신 신호 감지!", "#FF3B5C"),
            (500, "#FF2A55", "⚡ SYSTEM OVERRIDE...", "#FFFFFF"),
            (650, "#141824", "📡 암호 해독: [비밀 아지트 좌표]", "#00F5D4"),
            (1100, "#1A1F2E", "🌙 말랑 비밀 아지트 스카우트 완료!", "#FFD700"),
        ]

        def _render_frame(bg_col, msg, fg_col, jitter_x=0):
            self.configure(bg=bg_col)
            self.delete("fx")
            if jitter_x:
                self.move(tk.ALL, jitter_x, 0)
            for y in range(10, 210, 14):
                self.create_line(0, y, 300, y, fill="#252B3B", tags="fx")
            self.create_rectangle(
                18, 82, 282, 128, fill="#0D1017", outline=fg_col, width=2, tags="fx"
            )
            self.create_text(
                150, 105, text=msg, font=("Malgun Gothic", 10, "bold"),
                fill=fg_col, tags="fx"
            )

        for idx, (delay, bg_c, text_msg, fg_c) in enumerate(steps):
            jx = (-6 if idx % 2 == 1 else 6) if 1 <= idx <= 3 else 0
            self.after(delay, lambda b=bg_c, m=text_msg,
                       f=fg_c, j=jx: _render_frame(b, m, f, j))

        def _finish():
            self.delete("fx")
            self.configure(bg=orig_bg)
            self.draw_ugly_cat()
            if on_complete:
                on_complete()

        self.after(1900, _finish)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("도트 고양이 꾸미기")
    root.configure(bg="#FFF8DC")

    cat = CatCanvas(root)
    cat.pack(padx=10, pady=10)
    cat.bind("<Button-1>", lambda e: cat.bounce_animation())

    panel = tk.Frame(root, bg="#FFF8DC")
    panel.pack(padx=10, pady=(0, 10))

    def add_choice(row, title, key):
        items = STYLE_CATALOG[key]
        names = {k: ("★ " if is_hidden(key, k) else "") +
                 v[0] for k, v in items.items()}
        reverse = {v: k for k, v in names.items()}
        var = tk.StringVar(value=names[cat.style[key]])
        tk.Label(panel, text=title, bg="#FFF8DC").grid(
            row=row, column=0, sticky="e", padx=4)
        menu = tk.OptionMenu(panel, var, *names.values(),
                             command=lambda v: cat.customize(**{key: reverse[v]}))
        menu.config(width=10)
        menu.grid(row=row, column=1, sticky="w", pady=1)

    labels = [("털색", "fur"), ("무늬", "pattern"), ("눈색", "eye"), ("눈모양", "eye_shape"),
              ("머리", "hat"), ("안경", "eyewear"), ("입", "mouth"), ("스티커", "sticker"), ("목", "neck")]
    for idx, (title, key) in enumerate(labels):
        add_choice(idx, title, key)

    blush = tk.BooleanVar(value=True)
    tk.Checkbutton(panel, text="볼터치", variable=blush, bg="#FFF8DC",
                   command=lambda: cat.customize(blush=blush.get())).grid(row=9, column=1, sticky="w")
    root.mainloop()
