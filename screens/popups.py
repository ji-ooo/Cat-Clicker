# screens/popups.py
import tkinter as tk
from cat_canvas import CatCanvas
from core.game_data import format_number
from config import STYLE_CATALOG, ACHIEVEMENTS, HIDDEN_ITEM_ACHIEVEMENTS, format_achievement_reward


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
        self._last_selected_part = None
        self._style_btns = {}

        self._build_ui()
        self.refresh()

        self.bind("<Escape>", lambda e: self.controller.activate_stealth_mode())
        self.bind("<space>", lambda e: self.controller.activate_stealth_mode())

    def _build_ui(self):
        self._bonus_lbl = tk.Label(
            self, text="", font=("Malgun Gothic", 10, "bold"),
            bg="#FFF8DC", fg="#C71585"
        )
        self._bonus_lbl.pack(pady=(8, 4))

        body_frame = tk.Frame(self, bg="#FFF8DC")
        body_frame.pack(padx=12, pady=4)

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
            wraplength=200, height=3, justify=tk.CENTER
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
        self._preview_style[category] = item_key
        self._last_selected_part = (category, item_key)
        self._preview_canvas.customize(**self._preview_style)
        self.refresh()

    def _on_blush_toggle(self):
        val = self._blush_var.get()
        self._preview_style["blush"] = val
        self._preview_canvas.customize(**self._preview_style)
        self.controller.handle_update_cat_style(blush=val)

    def _reset_preview(self):
        self._preview_style = dict(self.data.cat_style)
        self._last_selected_part = None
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
                is_sec = HIDDEN_ITEM_ACHIEVEMENTS.get(
                    (cat_key, item_key), {}).get("secret", False)
                locked_name = "???" if is_sec else base_label
                btn.config(
                    text=f"🔒 {locked_name} (+{fmt_pct(bonus)})\n(업적해금)",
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

        if locked_hidden_list:
            cnt = len(locked_hidden_list)
            status_text = f"✨ 히든 파츠 {cnt}개 미리보기 중! (업적 달성 시 해금)"
            status_fg = "#8B008B"
            self._btn_apply.config(
                text="🔒 히든 업적 달성 필요",
                bg="#9370DB", fg="#FFFFFF", state=tk.DISABLED
            )
        elif unowned_list:
            cnt = len(unowned_list)
            price_str = format_number(total_price)
            bonus_pct = fmt_pct(total_bonus)

            if self.data.churu >= total_price:
                status_text = f"미보유 {cnt}개 선택됨 (생산력 +{bonus_pct} 증가!)"
                status_fg = "#C71585"
                self._btn_apply.config(
                    text=f"💰 {cnt}개 일괄 구매 & 장착\n({price_str} 츄르)",
                    bg="#FF1493", fg="#FFFFFF", state=tk.NORMAL
                )
            else:
                status_text = f"미보유 {cnt}개 합계 부족! (보너스 +{bonus_pct})"
                status_fg = "#DC143C"
                self._btn_apply.config(
                    text=f"🔒 츄르 부족 ({price_str})",
                    bg="#A9A9A9", fg="#FFFFFF", state=tk.DISABLED
                )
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

        if self._last_selected_part in HIDDEN_ITEM_ACHIEVEMENTS:
            ach = HIDDEN_ITEM_ACHIEVEMENTS[self._last_selected_part]
            slot, ikey = self._last_selected_part
            item_name = STYLE_CATALOG[slot][ikey][0]
            is_unlocked = ikey in self.data.unlocked_styles.get(slot, [])
            is_secret = ach.get("secret", False)

            if is_unlocked:
                status_text = f"★ [{item_name}] 업적 「{ach['name']}」 보상\n({ach['desc']})"
                status_fg = "#B8860B"
            elif is_secret:
                status_text = "🔒 비밀 히든 파츠 「???」\n조건: ??? (플레이하다 보면 발견!)"
                status_fg = "#8B008B"
            else:
                status_text = f"🔒 [{item_name}] 업적 「{ach['name']}」 필요\n조건: {ach['desc']}"
                status_fg = "#8B008B"
            self._status_lbl.config(text=status_text, fg=status_fg)


class AchievementPopup(tk.Toplevel):
    """업적 도감 팝업 창"""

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

        self.bind("<Escape>", lambda e: self.controller.activate_stealth_mode())
        self.bind("<space>", lambda e: self.controller.activate_stealth_mode())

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
        self._summary_lbl = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 10, "bold"),
            bg="#FFF8DC",
            fg="#8B4513"
        )
        self._summary_lbl.pack(pady=(8, 4))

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
        self.bind("<Destroy>", lambda e: self.unbind_all(
            "<MouseWheel>") if e.widget is self else None)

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
            is_secret = ach.get("secret", False)

            if is_secret and not done:
                lbl.config(
                    text=f"[{ach['category']}] ???   (🔒 비밀 업적)\n• 조건: ???\n• 🎁 보상: ???",
                    font=("Malgun Gothic", 9, "normal"),
                    bg="#F5F5F5",
                    fg="#777777"
                )
                continue

            cur = self.data.stats.get(ach["stat"], 0)
            if "seconds" in ach["stat"]:
                prog = f"{int(cur // 60)}/{int(ach['goal'] // 60)}분"
            else:
                prog = f"{format_number(min(cur, ach['goal']))}/{format_number(ach['goal'])}"

            reward_desc = format_achievement_reward(ach, short=False)
            status = "✅ 완료" if done else f"🔒 {prog}"

            lbl.config(
                text=f"[{ach['category']}] {ach['name']}   ({status})\n• 조건: {ach['desc']}\n• 🎁 보상: {reward_desc}",
                font=("Malgun Gothic", 9, "bold" if done else "normal"),
                bg="#E8F5E9" if done else "#FFFFFF",
                fg="#2E8B57" if done else "#444444"
            )


class ManualPopup(tk.Toplevel):
    """게임 전체 가이드 및 단축키 설명서 팝업 (모달리스 - 켜두고 플레이 가능)"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.title("📖 말랑 고양이 키우기 - 게임 설명서")
        self.geometry("620x560")
        self.configure(bg="#FFF8DC")
        self.resizable(False, False)
        self.transient(controller.root)

        self._build_ui()

        self.bind("<Escape>", self._on_stealth_key)
        self.bind("<space>", self._on_stealth_key)

    def _on_stealth_key(self, event=None):
        self.destroy()
        self.controller.activate_stealth_mode()

    def _build_ui(self):
        tk.Label(
            self,
            text="매뉴얼",
            font=("Malgun Gothic", 12, "bold"),
            bg="#FFF8DC",
            fg="#8B4513"
        ).pack(pady=(12, 6))

        container = tk.Frame(self, bg="#FFF8DC")
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=4)

        txt = tk.Text(
            container,
            font=("Malgun Gothic", 9),
            bg="#FFFFFF",
            fg="#333333",
            wrap=tk.NONE,
            padx=14,
            pady=12,
            relief=tk.GROOVE,
            bd=2
        )
        scrollbar = tk.Scrollbar(
            container, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=scrollbar.set)

        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        guide_content = (
            "🚨 [1. 긴급 은신 및 루팡 수칙]\n"
            "• [Spacebar]: 상사 접근 시 0.1초 만에 메모장(Notepad)으로 위장합니다.\n"
            "• [Esc]: 안전이 확보되면 다시 고양이 집사로 복귀합니다.\n"
            "• 은신 효율 페널티: 메모장 및 트레이 숨김 상태에서는 기본 생산 효율이 10%로 감소합니다.\n"
            "• 창 닫기(X): 시스템 트레이로 숨겨지며 백그라운드에서 계속 츄르가 적립됩니다.\n"
            "  (트레이 아이콘에 마우스를 올리면 현재 츄르를 '작성 글자 수'로 위장 표시합니다.)\n\n"
            "🐾 [2. 집사 기본기 및 출석·연차·특별 티켓]\n"
            "• 쓰다듬기: 고양이를 클릭할 때마다 클릭 파워만큼 즉시 츄르를 획득합니다.\n"
            "• 고양이 영입: 좌클릭(1마리) / 우클릭(10마리 한 번에 영입)을 지원합니다.\n"
            "• 정밀 수치 확인: 상단 보유 츄르에 마우스를 올리면 소수점까지 정확히 공개됩니다.\n"
            "• 구간 돌파 보너스: 고양이(10마리마다 무한 증폭) 및 클릭 업글(10/20/30/40/50Lv)\n"
            "  달성 시마다 생산량이 폭발적으로 뻥튀기됩니다.\n"
            "• 주말 자동 패스: 토요일과 일요일은 미접속해도 연속 출석이 끊기지 않습니다.\n"
            "• 연차 휴가권(최대 5장): 시작 시 2장 지급되며, 평일 3일 출석마다 1장씩 충전됩니다.\n"
            "  평일 결근(공휴일 포함) 시 연차가 자동 소모되어 연속 출석을 지켜주며,\n"
            "  연차가 모두 떨어져 끊길 위기에는 츄르로 긴급 연차 사유서를 구매해 복구할 수 있습니다.\n"
            "• 일일 출석 보상: 출석 시 생산량 3분/5분/10분치 츄르를 지급하며,\n"
            "  5일 단위 확정(5일: 성과금 / 10일: 법인카드) 및 매일 10% 확률로 특별 티켓을 획득합니다.\n"
            "  (각 정규 1장까지 영구 보관되며, 초과 획득한 임시 티켓은 게임 종료 시 소멸됩니다.)\n\n"
            "💰 [3. 업그레이드 상점 가이드 (전 항목 환생 후에도 영구 유지)]\n"
            "• 법인카드 사용: 업그레이드 항목을 [우클릭]하면 츄르 소모 없이 1레벨 무료 강화됩니다.\n"
            "• 젤리 장갑 / 마사지기 [영구]: 클릭 파워 강화 (+합산 10Lv마다 시너지 보너스 증폭)\n"
            "• 커피 믹스 야근 [영구]: 메모장 위장 중 자동 생산 효율 증가 (최대 100%+α)\n"
            "• 자동 급식기 [영구]: 트레이/최소화 숨김 중 생산 효율 증가 (최대 100%+α)\n"
            "• 캣닙 재배단지 [영구]: 초당 생산량(CPS)과 클릭 파워를 동시에 펌핑합니다.\n\n"
            "🎰 [4. 황금 츄르 룰렛 & 성과금 티켓]\n"
            "• 보유 츄르의 1~100%를 걸고 결과에 따라 최대 3배 잭팟에 도전하세요!\n"
            "• 성과금 티켓: 보유 시 보유 츄르의 20% 규모로 원금 차감 및 페널티 없이 무료 가챠가 가능합니다.\n"
            "• 안전 구간(35% 미만): 극악 페널티(0.6%)가 면제되는 소확행 구간입니다.\n"
            "• 위험 구간(35% 이상): 0.6% 확률로 아래의 치명적 페널티가 발동합니다!\n"
            "  - 1차 당첨(정상 상태): 환생 1단계 임시 강등(저주) 및 다음 환생 잠금\n"
            "    (가챠 화면에서 원래 환생 요구량의 30%를 보석금으로 내야 복구됩니다.)\n"
            "  - 2차 당첨(저주 상태에서 중복 당첨): 환생 1단계 영구 강등! (복구 불가)\n"
            "  - 미환생(0단계) 상태: 남은 보유 츄르 전액 파산(0원 초기화)!\n\n"
            "🎨 [5. 부티크 코디 & 비밀 업적]\n"
            "• 꾸미기 파츠는 사두기만 해도 착용 여부와 무관하게 영구 보너스가 적용됩니다.\n"
            "• 특정 조건이나 숨겨진 비밀 업적(???) 달성 시 희귀 히든 파츠가 해금됩니다.\n"
            "• 메모장/트레이 중에 달성한 업적은 일반 화면 복귀 시 한 번에 보고됩니다.\n\n"
            "📝 [6. 메모장(스텔스 모드) 위장 항목 대응표]\n"
            "• 상단 영수증 금액: 현재 보유 츄르 / 우측 멤버십 갱신: 환생 (저주 시 위약금 납부)\n"
            "• 페이백 응모: 룰렛 가챠 ([10%] [35%] [70%] [100%] 베팅 및 [성과금] 무료 응모)\n"
            "• 근태 현황: 연속 출석일수, 잔여 연차, 보유 법인카드(법카) 현황 표시\n"
            "• 이마트 장보기: 모짜렐라(치즈) / 삼겹살(삼색이) / 블랙타이거 새우(까만 뚱냥이)\n"
            "• 다이소 구매 목록: 고무장갑(장갑) / 어깨 안마기(마사지기) / 커피믹스(야근 모드)\n"
            "  주방 타이머(자동 급식기) / 미니 화분 상토(캣닙 재배단지) — 우클릭 시 법인카드 결제\n"
            "• 영수증 스탬프 미션: 업적 달성 현황 체크리스트\n\n"
            "🔮 [7. 최종 목표 및 시즌 2 예고]\n"
            "• 최종 목표: 환생 10단계 '고양이 신' 등극\n"
            "• 시즌 2 업데이트: 신규 콘텐츠 준비 중!"
        )
        txt.insert("1.0", guide_content)
        txt.config(state=tk.DISABLED)

        tk.Button(
            self,
            text="닫기",
            font=("Malgun Gothic", 9, "bold"),
            bg="#708090",
            fg="#FFFFFF",
            width=16,
            command=self.destroy
        ).pack(pady=(8, 12))
