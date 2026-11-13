# screens/popups.py
import tkinter as tk
from cat_canvas import CatCanvas
from game_data import format_number
from config import STYLE_CATALOG, ACHIEVEMENTS


class CustomizePopup(tk.Toplevel):
    """고양이 부티크 피팅룸 팝업 창"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.data = controller.data

        self.title("고양이 부티크 피팅룸")
        self.configure(bg="#FFF8DC")
        self.resizable(False, False)
        self.transient(controller.root)

        self._preview_style = dict(self.data.cat_style)
        self._style_btns = {}

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self._bonus_lbl = tk.Label(
            self, text="", font=("Malgun Gothic", 10, "bold"),
            bg="#FFF8DC", fg="#C71585"
        )
        self._bonus_lbl.pack(pady=(8, 4))

        body_frame = tk.Frame(self, bg="#FFF8DC")
        body_frame.pack(padx=12, pady=4)

        # 왼쪽: 미리보기 캔버스 및 결제 버튼
        left_frame = tk.LabelFrame(
            body_frame, text="🪞 스타일 미리보기", font=("Malgun Gothic", 9, "bold"),
            bg="#FFF8DC", fg="#8B4513", padx=8, pady=8
        )
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

        self._preview_canvas = CatCanvas(
            left_frame, width=210, height=185, bg="#FFF5EE")
        self._preview_canvas.pack(pady=(2, 6))
        self._preview_canvas.OFFSET_X = -45
        self._preview_canvas.OFFSET_Y = 30
        self._preview_canvas.customize(**self._preview_style)

        self._status_lbl = tk.Label(
            left_frame, text="파츠를 눌러 미리 입혀보세요!",
            font=("Malgun Gothic", 8, "bold"), bg="#FFF8DC", fg="#5C3317",
            wraplength=195, height=2
        )
        self._status_lbl.pack(pady=(0, 4))

        self._btn_apply = tk.Button(
            left_frame,
            text="파츠를 선택해 주세요",
            font=("Malgun Gothic", 9, "bold"),
            bg="#D3D3D3", fg="#666666",
            width=21, height=2,
            state=tk.DISABLED,
            command=self._confirm_action
        )
        self._btn_apply.pack(pady=3)

        tk.Button(
            left_frame,
            text="↺ 입혀본 것 초기화",
            font=("Malgun Gothic", 8),
            bg="#FFE4C4", fg="#8B4513",
            width=21,
            command=self._reset_preview
        ).pack(pady=2)

        self._blush_var = tk.BooleanVar(
            value=self.data.cat_style.get("blush", True))
        tk.Checkbutton(
            left_frame,
            text="볼터치 표시 (무료)",
            variable=self._blush_var,
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFF8DC", fg="#5C3317",
            command=self._on_blush_toggle
        ).pack(pady=(6, 0))

        # 오른쪽: 카테고리별 파츠 선택 버튼
        right_frame = tk.Frame(body_frame, bg="#FFF8DC")
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH)

        categories = [
            ("털색", "fur"), ("무늬", "pattern"), ("눈색", "eye"),
            ("눈모양", "eye_shape"), ("모자", "hat"), ("안경", "eyewear"),
            ("목장식", "neck"), ("입", "mouth"), ("스티커", "sticker"),
        ]

        for idx_cat, (title, cat_key) in enumerate(categories):
            col_group = idx_cat // 5
            row_group = idx_cat % 5

            cat_box = tk.LabelFrame(
                right_frame, text=f" {title} ", font=("Malgun Gothic", 8, "bold"),
                bg="#FFF8DC", fg="#5C3317", padx=4, pady=2
            )
            cat_box.grid(row=row_group, column=col_group,
                         padx=4, pady=2, sticky="nsew")

            for idx, (item_key, (label, _, _)) in enumerate(STYLE_CATALOG[cat_key].items()):
                btn = tk.Button(
                    cat_box, text=label, font=("Malgun Gothic", 8),
                    width=10, relief=tk.GROOVE, cursor="hand2",
                    command=lambda c=cat_key, i=item_key: self._on_select(c, i)
                )
                btn.grid(row=idx // 3, column=idx % 3, padx=1.5, pady=1.5)
                self._style_btns[(cat_key, item_key)] = (btn, label)

        tk.Button(
            self,
            text="닫기",
            font=("Malgun Gothic", 9, "bold"),
            bg="#708090", fg="#FFFFFF",
            width=16,
            command=self.destroy
        ).pack(pady=(4, 8))

    def _on_select(self, category, item_key):
        # 히든 아이템도 미리보기는 허용하고, 실제 장착/구매 버튼만 잠금 처리
        self._preview_style[category] = item_key
        self._preview_canvas.customize(**self._preview_style)
        self.refresh()

    def _on_blush_toggle(self):
        val = self._blush_var.get()
        self._preview_style["blush"] = val
        self._preview_canvas.customize(**self._preview_style)
        self.controller.handle_update_cat_style(blush=val)

    def _reset_preview(self):
        self._preview_style = dict(self.data.cat_style)
        self._blush_var.set(self._preview_style.get("blush", True))
        self._preview_canvas.customize(**self._preview_style)
        self.refresh()

    def _confirm_action(self):
        self.controller.handle_apply_outfit(dict(self._preview_style))

    def refresh(self):
        if not self.winfo_exists():
            return

        owned_cnt, bonus_ratio = self.data.get_style_collection_bonus()
        total_collectible = sum(
            1 for items in STYLE_CATALOG.values() for (_, p, _) in items.values() if p != 0
        )
        self._bonus_lbl.config(
            text=f"✨ 컬렉션 보너스: +{int(round(bonus_ratio * 100))}% 생산력 ({owned_cnt}/{total_collectible}개 수집) ✨"
        )

        def fmt_pct(b):
            val = round(b * 100, 1)
            return f"{int(val)}%" if val.is_integer() else f"{val}%"

        for (cat_key, item_key), (btn, base_label) in self._style_btns.items():
            unlocked = item_key in self.data.unlocked_styles.get(cat_key, [])
            equipped = self.data.cat_style.get(cat_key) == item_key
            is_previewing = self._preview_style.get(cat_key) == item_key
            price, bonus = self.data.get_style_info(cat_key, item_key)
            hidden_item = (price == -1)
            bonus_tag = f" (+{fmt_pct(bonus)})" if bonus > 0 else ""

            relief_style = tk.SUNKEN if is_previewing else tk.GROOVE

            if equipped:
                prefix = "★" if hidden_item else "✔"
                btn.config(
                    text=f"{prefix} {base_label}{bonus_tag}",
                    bg="#FFB6C1", fg="#8B0000",
                    font=("Malgun Gothic", 8, "bold"), relief=relief_style
                )
            elif unlocked:
                prefix = "👀 " if is_previewing else (
                    "★ " if hidden_item else "")
                btn.config(
                    text=f"{prefix}{base_label}{bonus_tag}",
                    bg="#C8E6C9" if is_previewing else (
                        "#FFF8DC" if hidden_item else "#E8F5E9"),
                    fg="#B8860B" if hidden_item else "#2E8B57",
                    font=("Malgun Gothic", 8, "bold"), relief=relief_style
                )
            elif hidden_item:
                btn.config(
                    text=f"🔒 히든 (+{fmt_pct(bonus)})\n(업적해금)",
                    bg="#E0E0E0", fg="#777777",
                    font=("Malgun Gothic", 7), relief=tk.GROOVE
                )
            else:
                can_afford = self.data.churu >= price
                prefix = "👀 " if is_previewing else ""
                btn.config(
                    text=f"{prefix}{base_label}\n{format_number(price)} (+{fmt_pct(bonus)})",
                    bg="#FFFACD" if is_previewing else (
                        "#FFFFFF" if can_afford else "#EEEEEE"),
                    fg="#000000" if can_afford else "#999999",
                    font=("Malgun Gothic", 8,
                          "bold" if is_previewing else "normal"),
                    relief=relief_style
                )

        unowned_list = []
        locked_hidden_list = []
        total_price = 0
        total_bonus = 0.0
        has_any_change = False

        for cat_key, item_key in self._preview_style.items():
            if self.data.cat_style.get(cat_key) != item_key:
                has_any_change = True
            if cat_key == "blush":
                continue
            if item_key not in self.data.unlocked_styles.get(cat_key, []):
                price, bonus = self.data.get_style_info(cat_key, item_key)
                if price < 0:
                    locked_hidden_list.append((cat_key, item_key))
                elif price > 0:
                    unowned_list.append((cat_key, item_key))
                    total_price += price
                    total_bonus += bonus

        # 1순위: 미해금 히든 파츠를 미리보기 중인 경우
        if locked_hidden_list:
            cnt = len(locked_hidden_list)
            self._status_lbl.config(
                text=f"✨ 히든 파츠 {cnt}개 미리보기 중! (업적 달성 시 해금)",
                fg="#8B008B"
            )
            self._btn_apply.config(
                text="🔒 히든 업적 달성 필요",
                bg="#9370DB", fg="#FFFFFF", state=tk.DISABLED
            )
        # 2순위: 유료 미보유 파츠가 포함된 경우
        elif unowned_list:
            cnt = len(unowned_list)
            price_str = format_number(total_price)
            bonus_pct = fmt_pct(total_bonus)

            if self.data.churu >= total_price:
                self._status_lbl.config(
                    text=f"미보유 {cnt}개 선택됨 (생산력 +{bonus_pct} 증가!)",
                    fg="#C71585"
                )
                self._btn_apply.config(
                    text=f"💰 {cnt}개 일괄 구매 & 장착\n({price_str} 츄르)",
                    bg="#FF1493", fg="#FFFFFF", state=tk.NORMAL
                )
            else:
                self._status_lbl.config(
                    text=f"미보유 {cnt}개 합계 부족! (보너스 +{bonus_pct})",
                    fg="#DC143C"
                )
                self._btn_apply.config(
                    text=f"🔒 츄르 부족 ({price_str})",
                    bg="#A9A9A9", fg="#FFFFFF", state=tk.DISABLED
                )
        # 3순위: 보유 중인 파츠로 갈아입기
        elif has_any_change:
            worn_bonus = sum(
                self.data.get_style_info(c, i)[1]
                for c, i in self._preview_style.items() if c != "blush"
            )
            self._status_lbl.config(
                text=f"보유 중인 코디입니다 (착용 파츠 합: +{fmt_pct(worn_bonus)})",
                fg="#2E8B57"
            )
            self._btn_apply.config(
                text="✨ 선택한 코디로 갈아입기",
                bg="#4CAF50", fg="#FFFFFF", state=tk.NORMAL
            )
        # 4순위: 변경 사항 없음
        else:
            worn_bonus = sum(
                self.data.get_style_info(c, i)[1]
                for c, i in self._preview_style.items() if c != "blush"
            )
            self._status_lbl.config(
                text=f"현재 착용 중 (착용 파츠 합: +{fmt_pct(worn_bonus)})",
                fg="#5C3317"
            )
            self._btn_apply.config(
                text="✔ 현재 장착 중",
                bg="#FFB6C1", fg="#8B0000", state=tk.DISABLED
            )


class AchievementPopup(tk.Toplevel):
    """업적 도감 팝업 창 (카테고리 탭 & 마우스 휠 스크롤 지원)"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.data = controller.data

        self.title("🏆 업적 도감")
        self.configure(bg="#FFF8DC")
        self.resizable(False, False)
        self.transient(controller.root)

        self._selected_tab = "전체"
        self._tab_buttons = {}
        self._ach_labels = {}

        self._build_ui()
        self.refresh()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        try:
            self.unbind_all("<MouseWheel>")
        except Exception:
            pass
        self.destroy()

    def _on_mousewheel(self, event):
        if self._canvas.winfo_exists():
            if self._canvas.yview() != (0.0, 1.0):
                self._canvas.yview_scroll(
                    int(-1 * (event.delta / 120)), "units")

    def _build_ui(self):
        # 1. 상단 요약 라벨
        self._summary_lbl = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 10, "bold"),
            bg="#FFF8DC",
            fg="#8B4513"
        )
        self._summary_lbl.pack(pady=(8, 4))

        # 2. 카테고리 탭 바
        tab_frame = tk.Frame(self, bg="#FFF8DC")
        tab_frame.pack(fill=tk.X, padx=10, pady=(0, 4))

        categories = ["전체"]
        for ach in ACHIEVEMENTS:
            if ach["category"] not in categories:
                categories.append(ach["category"])

        for cat in categories:
            btn = tk.Button(
                tab_frame,
                text=cat,
                font=("Malgun Gothic", 8, "bold"),
                relief=tk.GROOVE,
                cursor="hand2",
                padx=6,
                pady=2,
                command=lambda c=cat: self._select_tab(c)
            )
            btn.pack(side=tk.LEFT, padx=2)
            self._tab_buttons[cat] = btn

        # 3. 스크롤 가능한 리스트 영역
        container = tk.Frame(self, bg="#FFF8DC")
        container.pack(fill=tk.BOTH, expand=True, padx=8, pady=(2, 8))

        self._canvas = tk.Canvas(
            container, bg="#FFF8DC", width=580, height=420, highlightthickness=0
        )
        scrollbar = tk.Scrollbar(
            container, orient="vertical", command=self._canvas.yview)
        self._scroll_frame = tk.Frame(self._canvas, bg="#FFF8DC")

        self._scroll_frame.bind(
            "<Configure>",
            lambda e: self._canvas.configure(
                scrollregion=self._canvas.bbox("all"))
        )
        self._canvas.create_window(
            (0, 0), window=self._scroll_frame, anchor="nw")
        self._canvas.configure(yscrollcommand=scrollbar.set)

        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.bind_all("<MouseWheel>", self._on_mousewheel)

        self._rebuild_cards()

    def _select_tab(self, category):
        if self._selected_tab == category:
            return
        self._selected_tab = category
        self._canvas.yview_moveto(0.0)
        self._rebuild_cards()
        self.refresh()

    def _rebuild_cards(self):
        for widget in self._scroll_frame.winfo_children():
            widget.destroy()
        self._ach_labels.clear()

        filtered = [
            ach for ach in ACHIEVEMENTS
            if self._selected_tab == "전체" or ach["category"] == self._selected_tab
        ]

        for ach in filtered:
            lbl = tk.Label(
                self._scroll_frame,
                text="",
                font=("Malgun Gothic", 9),
                bg="#FFFFFF",
                fg="#555555",
                anchor="w",
                justify=tk.LEFT,
                wraplength=540,
                padx=10,
                pady=6,
                width=74,
                relief=tk.GROOVE,
                bd=1
            )
            lbl.pack(fill=tk.X, padx=4, pady=3)
            self._ach_labels[ach["id"]] = lbl

        self._scroll_frame.update_idletasks()
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def refresh(self):
        if not self.winfo_exists():
            return

        total_cnt = len(ACHIEVEMENTS)
        done_cnt = len(self.data.unlocked_achievements)
        self._summary_lbl.config(
            text=f"🏆 업적 달성 현황: {done_cnt} / {total_cnt}개 완료"
        )

        for cat, btn in self._tab_buttons.items():
            if cat == self._selected_tab:
                btn.config(bg="#FFB6C1", fg="#8B0000", relief=tk.SUNKEN)
            else:
                btn.config(bg="#FFE4C4", fg="#5C3317", relief=tk.GROOVE)

        for ach in ACHIEVEMENTS:
            lbl = self._ach_labels.get(ach["id"])
            if not lbl:
                continue

            done = ach["id"] in self.data.unlocked_achievements
            cur = self.data.stats.get(ach["stat"], 0)
            if "seconds" in ach["stat"]:
                prog = f"{int(cur // 60)}/{int(ach['goal'] // 60)}분"
            else:
                prog = f"{format_number(min(cur, ach['goal']))}/{format_number(ach['goal'])}"

            rew = ach["reward"]
            reward_desc = rew[3] if len(rew) >= 4 else "히든 꾸미기 파츠"
            status = "✅ 완료" if done else f"🔒 {prog}"

            lbl.config(
                text=f"[{ach['category']}] {ach['name']}   ({status})\n• 조건: {ach['desc']}\n• 🎁 보상: {reward_desc}",
                font=("Malgun Gothic", 9, "bold" if done else "normal"),
                bg="#E8F5E9" if done else "#FFFFFF",
                fg="#2E8B57" if done else "#444444"
            )
