import math
import tkinter as tk
from config import STYLE_CATALOG, is_hidden

# 색상/렌더링 전용 데이터만 유지
FURS = {
    "cheese": {"fill": "#F4A460", "outline": "#D2691E", "line": "#8B4513", "stripe": "#D2691E", "patch": "#FFF5E6"},
    "gray":   {"fill": "#B4B4BE", "outline": "#6B6B78", "line": "#3E3E48", "stripe": "#80808E", "patch": "#F0F0F0"},
    "black":  {"fill": "#4E4E56", "outline": "#26262A", "line": "#151515", "stripe": "#3A3A40", "patch": "#F5F5F5"},
    "white":  {"fill": "#FCFBF6", "outline": "#BDB7AB", "line": "#6B5B4B", "stripe": "#DDD6C8", "patch": "#F4A460"},
    "choco":  {"fill": "#9A6644", "outline": "#5C3A24", "line": "#2E1C10", "stripe": "#70472D", "patch": "#F3E2CF"},
    "cream":  {"fill": "#FBE3B8", "outline": "#D9A86C", "line": "#7A5230", "stripe": "#E8B97E", "patch": "#C98B4F"},
    "blue":   {"fill": "#93A6BA", "outline": "#5A6E82", "line": "#2C3A48", "stripe": "#71859B", "patch": "#EEF2F5"},
    "gold":   {"fill": "#F7C948", "outline": "#B8860B", "line": "#6B4A00", "stripe": "#E0A800", "patch": "#FFF3B0", "shine": True},
}

EYES = {
    "brown": {"color": "#8B4513"},
    "green": {"color": "#3E8E41"},
    "blue":  {"color": "#3A6EA5"},
    "gold":  {"color": "#D49A12"},
    "odd":   {"color": "#3A6EA5", "right": "#D49A12"},
}

INNER_EAR = "#F5A3B5"
BLUSH = "#FFB6C1"

class CatCanvas(tk.Canvas):
    # 모자/목도리 공간을 위해 고양이 전체를 아래로 내려 그림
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
        # 기본 스타일 지정 및 상속 초기화
        kwargs.setdefault("width", 300)
        kwargs.setdefault("height", 210)   # 모자/목도리 공간 확보 (기존 150)
        kwargs.setdefault("bg", "#FFF8DC")
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(parent, **kwargs)

        self.style = dict(self.DEFAULT_STYLE)
        self.draw_ugly_cat()

    # ─────────────────────────────────────────
    #  외부 API
    # ─────────────────────────────────────────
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
        """저장용: 현재 꾸미기 상태 dict 복사본"""
        return dict(self.style)

    # ─────────────────────────────────────────
    #  유틸
    # ─────────────────────────────────────────
    @staticmethod
    def _rot(points, cx, cy, deg):
        """점 목록을 (cx, cy) 기준으로 회전 → 삐딱한 소품용"""
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        out = []
        for i in range(0, len(points), 2):
            x, y = points[i] - cx, points[i + 1] - cy
            out += [cx + x * c - y * s, cy + x * s + y * c]
        return out

    @staticmethod
    def _mix(c1, c2, t):
        """두 색을 t 비율로 섞음 (0이면 c1, 1이면 c2)"""
        a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
        b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
        return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))

    def _sparkle(self, cx, cy, r, color):
        """네 갈래 반짝이"""
        k = r * 0.28
        return self.create_polygon(cx, cy - r, cx + k, cy - k, cx + r, cy,
                                   cx + k, cy + k, cx, cy + r, cx - k, cy + k,
                                   cx - r, cy, cx - k, cy - k,
                                   fill=color, outline="")

    def _circle(self, cx, cy, r, **kw):
        return self.create_oval(cx - r, cy - r, cx + r, cy + r, **kw)

    # ─────────────────────────────────────────
    #  메인 그리기
    # ─────────────────────────────────────────
    def draw_ugly_cat(self):
        self.delete(tk.ALL)
        fur = FURS[self.style["fur"]]
        line = fur["line"]

        # 얼굴형 (세로로 길쭉하게 조정)
        self.create_oval(
            70, 25, 230, 135, fill=fur["fill"], outline=fur["outline"], width=3
        )

        # 짝짝이 귀 (왼쪽 쫑긋, 오른쪽 삐딱)
        self.create_polygon(
            85, 40, 65, 5, 115, 32,
            fill=fur["fill"], outline=fur["outline"], width=3
        )
        self.create_polygon(
            215, 40, 235, 15, 185, 32,
            fill=fur["fill"], outline=fur["outline"], width=3
        )
        # 귀 안쪽 분홍
        self.create_polygon(88, 34, 73, 13, 106, 31, fill=INNER_EAR, outline="")
        self.create_polygon(212, 34, 228, 21, 194, 31, fill=INNER_EAR, outline="")

        if fur.get("shine"):
            self.create_arc(92, 32, 150, 80, start=100, extent=55,
                            style=tk.ARC, outline="#FFF6C8", width=4)
            self._sparkle(206, 50, 5, "#FFFFFF")

        self._draw_pattern(fur)

        self._draw_eyes(fur)

        self._draw_eyewear()

        # 억울한 눈썹 (시옷 모양) – 안경 위에 그려서 표정 유지
        self.create_line(95, 47, 120, 52, fill=line, width=3, capstyle=tk.ROUND)
        self.create_line(205, 47, 180, 52, fill=line, width=3, capstyle=tk.ROUND)

        # 코
        self.create_oval(143, 75, 157, 85, fill="#CD5C5C", outline=line)

        # 메롱 혀는 입선 아래에 깔림
        if self.style["mouth"] == "tongue":
            self.create_oval(143, 94, 157, 111, fill="#FF8FA3",
                             outline="#C2185B", width=2)
            self.create_line(150, 98, 150, 106, fill="#C2185B", width=1.5)

        # 입 (턱이 길어진 만큼 멍청하게 벌어진 ㅅ 모양)
        self.create_line(150, 85, 135, 102, fill=line, width=3)
        self.canvas_mouth_right = self.create_line(
            150, 85, 165, 102, fill=line, width=3)

        self._draw_mouth_item(fur)
        self._draw_disguise()

        # 삐죽삐죽한 수염
        self.create_line(85, 80, 45, 75, fill=line, width=2)
        self.create_line(83, 90, 38, 95, fill=line, width=2)
        self.create_line(85, 100, 47, 115, fill=line, width=2)
        self.create_line(215, 80, 255, 75, fill=line, width=2)
        self.create_line(217, 90, 262, 95, fill=line, width=2)
        self.create_line(215, 100, 253, 115, fill=line, width=2)

        # 홍조 볼터치
        if self.style["blush"]:
            self.create_oval(78, 90, 98, 102, fill=BLUSH, outline="")
            self.create_oval(202, 90, 222, 102, fill=BLUSH, outline="")

        self._draw_sticker()
        self._draw_neck()
        self._draw_hat()

        # 전체를 아래로 이동 (모자 공간)
        self.move(tk.ALL, self.OFFSET_X, self.OFFSET_Y)

    # ─────────────────────────────────────────
    #  고양이 자체 꾸미기: 무늬
    # ─────────────────────────────────────────
    def _draw_pattern(self, fur):
        p = self.style["pattern"]
        if p == "tabby":
            c = fur["stripe"]
            # 이마의 M자 줄무늬
            for pts in ((139, 31, 142, 44), (150, 28, 150, 45), (161, 31, 158, 44)):
                self.create_line(*pts, fill=c, width=3, capstyle=tk.ROUND)
            # 볼 옆 줄무늬
            for y in (66, 76):
                self.create_line(75, y, 90, y + 2, fill=c, width=3, capstyle=tk.ROUND)
                self.create_line(225, y, 210, y + 2, fill=c, width=3, capstyle=tk.ROUND)

        elif p == "patch":
            c = fur["patch"]
            # 오른쪽 눈을 덮는 큰 얼룩 + 이마 작은 점
            self.create_oval(163, 43, 214, 86, fill=c, outline="")
            self.create_oval(100, 37, 121, 50, fill=c, outline="")

        elif p == "tuxedo":
            c = "#FFFFFF" if self.style["fur"] != "white" else "#FFF4E8"
            # 이마부터 내려오는 흰 줄 + 흰 주둥이
            self.create_polygon(144, 78, 150, 42, 156, 78,
                                fill=c, outline="", smooth=True)
            self.create_oval(122, 72, 178, 118, fill=c, outline="")

        elif p == "calico":
            # 주황 + 까만 얼룩 (하양 털에서 제일 예쁨)
            self.create_oval(165, 40, 215, 84, fill="#E8964A", outline="")
            self.create_oval(104, 33, 132, 46, fill="#3A3A40", outline="")
            self.create_oval(186, 98, 210, 116, fill="#3A3A40", outline="")

        elif p == "point":
            # 샴: 코·입 주변이 진하게
            mask = self._mix(fur["fill"], fur["outline"], 0.55)
            self.create_oval(124, 70, 176, 114, fill=mask, outline="")

        elif p == "galaxy":
            # 이마의 보랏빛 성운 + 얼굴 곳곳 별
            self.create_polygon(104, 44, 122, 32, 150, 28, 180, 30, 196, 40,
                                182, 46, 158, 42, 132, 48, smooth=True,
                                fill="#4B3FA8", outline="")
            self.create_polygon(128, 40, 150, 33, 176, 35, 160, 40,
                                smooth=True, fill="#7E6FE0", outline="")
            for x, y, r, col in ((132, 38, 5, "#FFFFFF"), (165, 36, 3.5, "#FFE066"),
                                 (116, 42, 3, "#FFFFFF"), (88, 72, 3.5, "#FFE066"),
                                 (212, 70, 4, "#FFFFFF"), (196, 118, 3, "#FFE066"),
                                 (104, 120, 3.5, "#FFFFFF"), (178, 42, 2.5, "#FFFFFF")):
                self._sparkle(x, y, r, col)

    # ─────────────────────────────────────────
    #  고양이 자체 꾸미기: 눈
    # ─────────────────────────────────────────
    def _draw_eyes(self, fur):
        line = fur["line"]
        eye = EYES[self.style["eye"]]
        colors = (eye["color"], eye.get("right", eye["color"]))
        shape = self.style["eye_shape"]

        if shape == "heart":
            for cx in (112.5, 187.5):
                self._heart(cx, 66, 12, fill="#FF5C7A", outline=line)
                self._circle(cx - 4, 62, 1.8, fill="white", outline="")
            return

        if shape == "dollar":
            for x0 in (100, 175):
                self.create_oval(x0, 55, x0 + 25, 75, fill="white",
                                 outline=line, width=2)
                self.create_text(x0 + 12.5, 65.5, text="$",
                                 font=("Arial", 13, "bold"), fill="#2E8B57")
            return

        if shape == "dot":
            # 흰자 없이 콩알만 (그래도 코쪽으로 몰림)
            self.create_oval(112, 60, 121, 70, fill=colors[0], outline=line)
            self.create_oval(179, 60, 188, 70, fill=colors[1], outline=line)
            self._circle(118, 63, 1.3, fill="white", outline="")
            self._circle(185, 63, 1.3, fill="white", outline="")
            return

        # 사시 눈 (흰자 + 코쪽으로 몰린 검은자)
        for (x0, px), col in zip(((100, 115), (175, 175)), colors):
            self.create_oval(x0, 55, x0 + 25, 75, fill="white",
                             outline=line, width=2)
            self.create_oval(px, 60, px + 10, 70, fill=col, outline=line)

        if shape == "sparkle":
            for hx in (118, 178):
                self._circle(hx, 62.5, 2.6, fill="white", outline="")
                self._circle(hx + 3.5, 67, 1.2, fill="white", outline="")
        else:
            # 눈 하이라이트 (작게 → 멍한 느낌 유지)
            self._circle(118, 62.5, 1.6, fill="white", outline="")
            self._circle(178, 62.5, 1.6, fill="white", outline="")

        if shape == "sleepy":
            # 털색 눈꺼풀로 위쪽 반을 덮음
            for x0 in (100, 175):
                self.create_arc(x0, 55, x0 + 25, 75, start=0, extent=180,
                                style=tk.CHORD, fill=fur["fill"],
                                outline=line, width=2)

    # ─────────────────────────────────────────
    #  장식: 입
    # ─────────────────────────────────────────
    def _draw_mouth_item(self, fur):
        m = self.style["mouth"]
        line = fur["line"]
        if m == "buck":
            self.create_rectangle(146, 86, 154, 95, fill="white",
                                  outline=line, width=1.5)
            self.create_line(150, 86, 150, 95, fill=line, width=1)

        elif m == "fish":
            body, edge = "#A9CCE3", "#4A7FA8"
            self.create_polygon(183, 97, 199, 88, 197, 97, 199, 106,
                                fill=body, outline=edge, width=2,
                                joinstyle=tk.ROUND)
            self.create_oval(146, 90, 186, 104, fill=body, outline=edge, width=2)
            self.create_line(170, 92, 166, 97, 170, 102, fill=edge, width=1.5)
            self._circle(154, 96, 2, fill="#1B2631", outline="")

        elif m == "churu":
            cx, cy, ang = 172, 99, -12
            tube = self._rot([150, 94, 194, 94, 194, 104, 150, 104], cx, cy, ang)
            self.create_polygon(tube, fill="#FFFFFF", outline="#9B8BC7",
                                width=2, joinstyle=tk.ROUND)
            label = self._rot([164, 94.5, 182, 94.5, 182, 103.5, 164, 103.5],
                              cx, cy, ang)
            self.create_polygon(label, fill="#B39DDB", outline="")
            tip = self._rot([194, 96, 200, 99, 194, 102], cx, cy, ang)
            self.create_polygon(tip, fill="#E8E0F5", outline="#9B8BC7", width=1.5)
            # 츄르 한 방울
            dx, dy = self._rot([152, 106], cx, cy, ang)
            self.create_oval(dx - 2.5, dy, dx + 2.5, dy + 6, fill="#E8A87C",
                             outline="")

        elif m == "mustache":
            for sgn in (-1, 1):
                self.create_line(150, 88, 150 + 9 * sgn, 84, 150 + 19 * sgn, 91,
                                 150 + 25 * sgn, 84, smooth=True, width=4,
                                 fill=line, capstyle=tk.ROUND)

    # ─────────────────────────────────────────
    #  장식: 얼굴 스티커
    # ─────────────────────────────────────────
    def _draw_sticker(self):
        st = self.style["sticker"]
        if st == "bandaid":
            cx, cy, ang = 108, 112, 25
            self.create_polygon(
                self._rot([95, 108, 121, 108, 121, 116, 95, 116], cx, cy, ang),
                fill="#F3C99B", outline="#C79A6B", width=1.5,
                joinstyle=tk.ROUND)
            self.create_polygon(
                self._rot([104, 108.5, 112, 108.5, 112, 115.5, 104, 115.5],
                          cx, cy, ang), fill="#E8B48A", outline="")
            for x in (99, 117):
                rx, ry = self._rot([x, 112], cx, cy, ang)
                self._circle(rx, ry, 0.9, fill="#C79A6B", outline="")

        elif st == "sweat":
            self.create_polygon(212, 40, 212, 40, 219, 54, 212, 61, 205, 54,
                                smooth=True, fill="#AEDFF7",
                                outline="#3A8FC4", width=1.5)
            self.create_line(209, 51, 209, 55, fill="white", width=1.5)

        elif st == "star":
            cx, cy, r = 112, 117, 7
            pts = []
            for i in range(10):
                a = math.radians(-90 + i * 36)
                rr = r if i % 2 == 0 else r * 0.45
                pts += [cx + rr * math.cos(a), cy + rr * math.sin(a)]
            self.create_polygon(pts, fill="#FFE066", outline="#E0A800",
                                width=1.5, joinstyle=tk.ROUND)

        elif st == "paw":
            pink = "#FF9EB5"
            self.create_oval(103, 112, 117, 123, fill=pink, outline="")
            for x, y in ((101, 109), (107, 106), (114, 106), (119, 109)):
                self._circle(x, y, 2.6, fill=pink, outline="")

        elif st == "darkcircle":
            for x0 in (99, 174):
                self.create_arc(x0, 66, x0 + 27, 82, start=200, extent=140,
                                style=tk.ARC, outline="#8E7CC3", width=3)

    # ─────────────────────────────────────────
    #  장식: 안경류
    # ─────────────────────────────────────────
    def _draw_eyewear(self):
        e = self.style["eyewear"]
        if e == "round":
            frame = "#B8860B"
            self._circle(112.5, 65, 18, outline=frame, width=2.5)
            self._circle(187.5, 65, 18, outline=frame, width=2.5)
            self.create_line(130, 63, 150, 58, 170, 63, fill=frame,
                             width=2.5, smooth=True)
            self.create_line(94, 61, 76, 57, fill=frame, width=2.5)
            self.create_line(206, 61, 224, 57, fill=frame, width=2.5)

        elif e == "sunglasses":
            lens, frame = "#2B2B3A", "#0F0F14"
            self.create_oval(94, 52, 131, 80, fill=lens, outline=frame, width=2)
            self.create_oval(169, 52, 206, 80, fill=lens, outline=frame, width=2)
            self.create_line(131, 62, 169, 62, fill=frame, width=3)
            self.create_line(94, 60, 76, 56, fill=frame, width=2.5)
            self.create_line(206, 60, 224, 56, fill=frame, width=2.5)
            # 반짝 광
            self.create_line(101, 60, 108, 56, fill="white", width=2)
            self.create_line(176, 60, 183, 56, fill="white", width=2)

        elif e == "heart":
            for cx in (112.5, 187.5):
                self._heart(cx, 66, 19, fill="#FF5C7A", outline="#B0193A")
                self.create_line(cx - 9, 59, cx - 4, 56, fill="white", width=2)
            self.create_line(131, 61, 169, 61, fill="#B0193A", width=2.5)
            self.create_line(94, 60, 76, 56, fill="#B0193A", width=2.5)
            self.create_line(206, 60, 224, 56, fill="#B0193A", width=2.5)

        elif e == "monocle":
            frame = "#B8860B"
            self._circle(187.5, 65, 17, outline=frame, width=3)
            self.create_line(197, 79, 206, 98, 200, 118, smooth=True,
                             fill=frame, width=1.5, dash=(3, 2))

        elif e == "eyepatch":
            strap = "#1C1C1C"
            self.create_line(100, 58, 80, 50, fill=strap, width=2.5)
            self.create_line(124, 57, 165, 40, 215, 45, smooth=True,
                             fill=strap, width=2.5)
            self.create_oval(97, 52, 128, 79, fill="#262626", outline=strap,
                             width=2)
            self.create_line(104, 58, 110, 56, fill="#555555", width=2)

    def _draw_disguise(self):
        """변장안경: 굵은 테 + 왕눈썹 + 가짜 코 + 콧수염 (얼굴 위 맨 앞에)"""
        if self.style["eyewear"] != "disguise":
            return
        black = "#1C1C1C"
        self._circle(112.5, 65, 16, outline=black, width=4)
        self._circle(187.5, 65, 16, outline=black, width=4)
        self.create_line(128, 63, 172, 63, fill=black, width=4)
        self.create_line(97, 62, 78, 57, fill=black, width=3)
        self.create_line(203, 62, 222, 57, fill=black, width=3)
        # 왕눈썹 (억울한 각도 유지)
        self.create_polygon(93, 44, 122, 48, 121, 54, 95, 51, fill=black,
                            outline=black, width=2, joinstyle=tk.ROUND)
        self.create_polygon(207, 44, 178, 48, 179, 54, 205, 51, fill=black,
                            outline=black, width=2, joinstyle=tk.ROUND)
        # 가짜 코 + 콧수염
        self.create_oval(139, 68, 161, 90, fill="#F2B8A0", outline="#B9785E",
                         width=2)
        self.create_polygon(150, 89, 135, 87, 124, 96, 138, 95, 150, 92,
                            162, 95, 176, 96, 165, 87, smooth=True,
                            fill=black, outline=black)

    def _heart(self, cx, cy, s, **kw):
        # 꼭짓점을 두 번 넣으면 smooth 곡선에서도 뾰족하게 유지됨
        pts = [
            cx, cy + s * 0.85, cx, cy + s * 0.85,
            cx - s, cy - s * 0.05,
            cx - s * 0.55, cy - s * 0.75,
            cx, cy - s * 0.35, cx, cy - s * 0.35,
            cx + s * 0.55, cy - s * 0.75,
            cx + s, cy - s * 0.05,
        ]
        return self.create_polygon(pts, smooth=True, width=2, **kw)

    # ─────────────────────────────────────────
    #  장식: 목
    # ─────────────────────────────────────────
    def _draw_neck(self):
        n = self.style["neck"]
        if n == "bell":
            self.create_arc(76, 30, 224, 139, start=238, extent=64,
                            style=tk.ARC, width=6, outline="#E53935")
            self._circle(150, 143, 8, fill="#FFD54F", outline="#B8860B", width=2)
            self.create_line(145, 146, 155, 146, fill="#8A6508", width=2)
            self._circle(150, 149, 1.5, fill="#8A6508", outline="")
            self.create_line(146, 139, 149, 137, fill="white", width=1.5)

        elif n == "bowtie":
            c, o = "#4A69BD", "#1E3799"
            self.create_polygon(150, 139, 131, 128, 133, 151,
                                fill=c, outline=o, width=2, joinstyle=tk.ROUND)
            self.create_polygon(150, 139, 169, 129, 167, 150,
                                fill=c, outline=o, width=2, joinstyle=tk.ROUND)
            for x, y in ((138, 135), (139, 144), (162, 135), (161, 144)):
                self._circle(x, y, 1.8, fill="white", outline="")
            self.create_oval(144, 133, 156, 145, fill=c, outline=o, width=2)

        elif n == "scarf":
            c, o, s = "#E74C3C", "#A93226", "#F5B7B1"
            # 늘어진 꼬리 (먼저 그려서 목 띠 아래로)
            self.create_polygon(166, 132, 184, 128, 187, 152, 170, 156,
                                fill=c, outline=o, width=2, joinstyle=tk.ROUND)
            self.create_line(171, 148, 185, 145, fill=s, width=2)
            self.create_line(170, 141, 184, 138, fill=s, width=2)
            for x in (173, 178, 183):
                self.create_line(x, 155, x, 160, fill=o, width=2)
            # 목 띠
            self.create_arc(74, 26, 226, 142, start=232, extent=76,
                            style=tk.ARC, width=12, outline=c)
            self.create_arc(74, 26, 226, 142, start=232, extent=76,
                            style=tk.ARC, width=2, outline=s, dash=(4, 4))

        elif n == "pearl":
            # 턱선을 따라 진주알
            for deg in range(236, 306, 8):
                a = math.radians(deg)
                x = 150 + 74 * math.cos(a)
                y = 84.5 - 54.5 * math.sin(a)
                self._circle(x, y, 4.2, fill="#FFFDF5", outline="#C8BFA8")
                self._circle(x - 1.3, y - 1.3, 1.1, fill="white", outline="")
            self._circle(150, 145, 6, fill="#FFF3F7", outline="#D5A6B8",
                         width=1.5)

        elif n == "bib":
            self.create_arc(120, 112, 180, 160, start=180, extent=180,
                            style=tk.CHORD, fill="#FFFFFF",
                            outline="#E091A8", width=2)
            self.create_arc(124, 116, 176, 156, start=200, extent=140,
                            style=tk.ARC, outline="#F5C6D3", width=1.5,
                            dash=(3, 3))
            self._heart(150, 146, 6, fill="#FF8FAB", outline="")

        elif n == "tie":
            c, o = "#C0392B", "#7B241C"
            self.create_polygon(146, 143, 154, 143, 158, 157, 150, 163,
                                142, 157, fill=c, outline=o, width=2,
                                joinstyle=tk.ROUND)
            self.create_line(145, 150, 155, 146, fill="#F5B7B1", width=2)
            self.create_line(144, 156, 157, 151, fill="#F5B7B1", width=2)
            self.create_polygon(144, 134, 156, 134, 154, 143, 146, 143,
                                fill=c, outline=o, width=2, joinstyle=tk.ROUND)

        elif n == "iou":
            rope = "#8B5A2B"
            self.create_line(124, 126, 133, 141, fill=rope, width=2)
            self.create_line(176, 126, 167, 141, fill=rope, width=2)
            self.create_polygon(129, 140, 171, 137, 172, 158, 130, 160,
                                fill="#F5E6C8", outline=rope, width=2,
                                joinstyle=tk.ROUND)
            self.create_text(150, 149, text="빚냥", angle=4,
                             font=("Malgun Gothic", 9, "bold"), fill="#A11A1A")

        elif n == "medal":
            self.create_polygon(137, 126, 146, 126, 153, 144, 146, 146,
                                fill="#3A6EA5", outline="#244B73", width=1.5)
            self.create_polygon(163, 126, 154, 126, 147, 144, 154, 146,
                                fill="#E53935", outline="#9E1F1C", width=1.5)
            self._circle(150, 151, 9, fill="#FFD54F", outline="#B8860B", width=2)
            self._circle(150, 151, 5.5, fill="", outline="#E0A800", width=1)
            self._sparkle(150, 151, 4, "#FFF6C8")

    # ─────────────────────────────────────────
    #  장식: 머리
    # ─────────────────────────────────────────
    def _draw_hat(self):
        h = self.style["hat"]
        if h == "party":
            ang, px, py = 9, 150, 32
            body = self._rot([122, 34, 178, 34, 152, -28], px, py, ang)
            self.create_polygon(body, fill="#FF8FAB", outline="#C2185B",
                                width=2, joinstyle=tk.ROUND)
            for x, y, col in ((140, 22, "#FFF176"), (160, 14, "#81D4FA"),
                              (150, 2, "#FFF176"), (163, 27, "#81D4FA"),
                              (151, -12, "#81D4FA")):
                rx, ry = self._rot([x, y], px, py, ang)
                self._circle(rx, ry, 3, fill=col, outline="")
            tx, ty = self._rot([152, -28], px, py, ang)
            self._circle(tx, ty, 6, fill="#FFE066", outline="#E0A800", width=2)

        elif h == "crown":
            ang, px, py = -8, 150, 32
            pts = self._rot([120, 34, 118, 4, 134, 18, 150, -2,
                             166, 18, 182, 4, 180, 34], px, py, ang)
            self.create_polygon(pts, fill="#FFD54F", outline="#B8860B",
                                width=2, joinstyle=tk.ROUND)
            band = self._rot([121, 26, 179, 26], px, py, ang)
            self.create_line(band, fill="#E0A800", width=2)
            for x, y, col in ((150, 18, "#E53935"), (133, 28, "#42A5F5"),
                              (167, 28, "#66BB6A")):
                rx, ry = self._rot([x, y], px, py, ang)
                self._circle(rx, ry, 3.5, fill=col, outline="#8A6508")
            for x, y in ((118, 4), (150, -2), (182, 4)):
                rx, ry = self._rot([x, y], px, py, ang)
                self._circle(rx, ry, 3, fill="#FFF3B0", outline="#B8860B")

        elif h == "beanie":
            ang, px, py = 6, 150, 32
            knit, edge, cuff = "#5DADE2", "#2E86C1", "#2E86C1"
            dome = self._rot([117, 30, 119, 6, 150, -6, 181, 6, 183, 30],
                             px, py, ang)
            self.create_polygon(dome, fill=knit, outline=edge, width=2,
                                smooth=True)
            band = self._rot([115, 24, 185, 24, 186, 36, 114, 36], px, py, ang)
            self.create_polygon(band, fill=cuff, outline="#1B4F72", width=2,
                                joinstyle=tk.ROUND)
            for x in range(122, 182, 8):
                self.create_line(self._rot([x, 26, x, 34], px, py, ang),
                                 fill="#85C1E9", width=2)
            bx, by = self._rot([150, -8], px, py, ang)
            self._circle(bx, by, 8, fill="#FDFEFE", outline="#AAB7B8", width=2)

        elif h == "ribbon":
            cx, cy, ang = 200, 30, 15
            c, o = "#FF6F91", "#C2185B"
            for wing in ([cx, cy, 181, 17, 183, 43], [cx, cy, 219, 17, 217, 43]):
                self.create_polygon(self._rot(wing, cx, cy, ang), fill=c,
                                    outline=o, width=2, joinstyle=tk.ROUND)
            for x, y in ((187, 26), (213, 26)):
                rx, ry = self._rot([x, y], cx, cy, ang)
                self._circle(rx, ry, 2, fill="white", outline="")
            self._circle(cx, cy, 5, fill=c, outline=o, width=2)

        elif h == "flower":
            cx, cy = 96, 30
            for i in range(5):
                a = math.radians(i * 72 - 90)
                self._circle(cx + 7 * math.cos(a), cy + 7 * math.sin(a), 6,
                             fill="#FFF0F5", outline="#E091A8", width=1.5)
            self._circle(cx, cy, 4, fill="#FFD54F", outline="#E0A800")
            # 잎사귀 하나
            self.create_polygon(104, 38, 116, 40, 108, 46, fill="#7CB342",
                                outline="#558B2F", smooth=True)

        elif h == "sprout":
            stem, leaf = "#558B2F", "#8BC34A"
            self.create_line(150, 27, 148, 16, 152, 6, smooth=True,
                             fill=stem, width=3, capstyle=tk.ROUND)
            self.create_polygon(151, 8, 151, 8, 140, -2, 128, 2, 137, 10,
                                smooth=True, fill=leaf, outline=stem, width=2)
            self.create_polygon(152, 6, 152, 6, 162, -8, 175, -6, 167, 6,
                                smooth=True, fill=leaf, outline=stem, width=2)

        elif h == "frog":
            ang, px, py = -5, 150, 32
            green, dark = "#7CC35A", "#3E7D2A"
            dome = self._rot([112, 34, 114, 10, 150, -2, 186, 10, 188, 34],
                             px, py, ang)
            self.create_polygon(dome, fill=green, outline=dark, width=2,
                                smooth=True)
            for ex in (128, 172):
                rx, ry = self._rot([ex, 2], px, py, ang)
                self._circle(rx, ry, 10, fill=green, outline=dark, width=2)
                self._circle(rx, ry, 6, fill="white", outline="")
                self._circle(rx + 1, ry + 1, 3, fill="#1B2631", outline="")
            smile = self._rot([138, 22, 150, 27, 162, 22], px, py, ang)
            self.create_line(smile, smooth=True, fill=dark, width=2)
            for x in (130, 170):
                rx, ry = self._rot([x, 20], px, py, ang)
                self._circle(rx, ry, 3, fill="#FFB6C1", outline="")

        elif h == "halo":
            gold = "#F7C948"
            self.create_oval(118, -18, 182, -2, outline="#E0A800", width=6)
            self.create_oval(118, -18, 182, -2, outline=gold, width=3)
            self._sparkle(186, -18, 5, "#FFE066")
            self._sparkle(112, -6, 3.5, "#FFE066")

        elif h == "ninja":
            navy, plate = "#2C3E50", "#BDC3C7"
            # 뒤로 날리는 매듭 꼬리
            self.create_line(196, 38, 222, 24, 238, 30, smooth=True,
                             fill=navy, width=5, capstyle=tk.ROUND)
            self.create_line(197, 41, 220, 44, 236, 54, smooth=True,
                             fill=navy, width=5, capstyle=tk.ROUND)
            self.create_polygon(104, 36, 150, 26, 197, 36, 198, 45,
                                150, 36, 103, 45, fill=navy, outline=navy,
                                width=2, joinstyle=tk.ROUND)
            self.create_polygon(138, 28, 162, 28, 162, 38, 138, 38,
                                fill=plate, outline="#7F8C8D", width=1.5)
            self.create_line(144, 33, 156, 33, fill="#7F8C8D", width=2)
            self._circle(198, 40, 4, fill=navy, outline="")

        elif h == "nightcap":
            ang, px, py = 4, 150, 32
            cap, edge = "#9FA8DA", "#5C6BC0"
            body = self._rot([118, 26, 121, 2, 146, -10, 176, -8, 200, 4,
                              214, 22, 207, 28, 194, 14, 182, 26],
                             px, py, ang)
            self.create_polygon(body, fill=cap, outline=edge, width=2,
                                smooth=True)
            for x, y in ((140, 6), (160, 0), (180, 8), (196, 14), (130, 18)):
                rx, ry = self._rot([x, y], px, py, ang)
                self._circle(rx, ry, 1.8, fill="white", outline="")
            band = self._rot([115, 24, 185, 24, 186, 35, 114, 35], px, py, ang)
            self.create_polygon(band, fill="#E8EAF6", outline=edge, width=2,
                                joinstyle=tk.ROUND)
            bx, by = self._rot([212, 28], px, py, ang)
            self._circle(bx, by, 7, fill="#FFF59D", outline="#E0C341", width=2)

        elif h == "headphones":
            band, cup, pad = "#3D3D46", "#FF6F91", "#2A2A30"
            self.create_arc(70, 0, 230, 120, start=12, extent=156,
                            style=tk.ARC, width=6, outline=band)
            for x0 in (58, 222):
                self.create_rectangle(x0, 42, x0 + 20, 74, fill=pad,
                                      outline=band, width=2)
                self.create_oval(x0 - 4 if x0 < 150 else x0 + 4, 40,
                                 x0 + 16 if x0 < 150 else x0 + 24, 76,
                                 fill=cup, outline=band, width=2)

    # ─────────────────────────────────────────
    #  애니메이션 (기존 유지)
    # ─────────────────────────────────────────
    def bounce_animation(self):
        """쓰다듬을 때 캔버스 내부 요소 전체가 튀는 효과"""
        self.move(tk.ALL, 0, -3)
        self.after(50, lambda: self.move(tk.ALL, 0, 3))


# ─────────────────────────────────────────────
#  테스트용 꾸미기 화면 (직접 실행 시)
# ─────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    root.title("못난이 고양이 꾸미기")
    root.configure(bg="#FFF8DC")

    cat = CatCanvas(root)
    cat.pack(padx=10, pady=10)
    cat.bind("<Button-1>", lambda e: cat.bounce_animation())

    panel = tk.Frame(root, bg="#FFF8DC")
    panel.pack(padx=10, pady=(0, 10))

    def add_choice(row, title, key):
        items = STYLE_CATALOG[key]
        names = {k: ("★ " if is_hidden(key, k) else "") + v[0] for k, v in items.items()}
        reverse = {v: k for k, v in names.items()}
        var = tk.StringVar(value=names[cat.style[key]])
        tk.Label(panel, text=title, bg="#FFF8DC").grid(row=row, column=0, sticky="e", padx=4)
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