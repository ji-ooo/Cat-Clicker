# screens/feature_screens.py
import time
import tkinter as tk
from tkinter import messagebox, simpledialog

from cat_canvas import CatCanvas
from relic_icons import make_relic_icon_canvas
from screens.popups import place_popup_beside_main
from config import (
    ACHIEVEMENTS,
    HIDDEN_ITEM_ACHIEVEMENTS,
    REBIRTH_SKILL_TREE,
    SKILL_NODE_MAP,
    STYLE_CATALOG,
    format_skill_value,
    format_achievement_reward,
)
from core.game_data import format_number
from core.mission_system import (
    APPRAISAL_SUCCESS_RATES,
    CRATE_TIERS,
    MAX_CONCURRENT_MISSIONS,
    SECRET_RELICS,
    evaluate_agent_traits,
    preview_squad_synergy,
)
from core.vault_system import (
    AGENT_HACK_SKILLS,
    VAULT_TIERS,
    format_vault_crate_odds,
    get_vault_tier_name,
)


# ==============================================================================
# [SCREEN 1] 고양이 부티크 피팅룸 (CustomizeScreen)
# ==============================================================================
class CustomizeScreen(tk.Frame):
    """고양이 부티크 피팅룸 메인 스크린"""

    # STYLE_CATALOG에 있는 부위만 탭으로 보여준다 (세트가 없으면 세트 탭도 숨김)
    CATEGORIES = [
        (label, key) for label, key in [
            ("세트", "set"), ("털색", "fur"), ("무늬", "pattern"), ("눈색", "eye"),
            ("눈모양", "eye_shape"), ("모자", "hat"), ("안경", "eyewear"),
            ("목장식", "neck"), ("입", "mouth"), ("스티커", "sticker"),
        ] if key in STYLE_CATALOG
    ]
    LOCKED_ON_SET = {"fur", "pattern", "eye", "eye_shape"}

    # ------------------------------------------
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ------------------------------------------
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FFF8DC")
        self.controller = controller
        self.data = controller.data

        self._preview_style = dict(self.data.cat_style)
        self._preview_style.setdefault("set", "none")
        if "set" not in STYLE_CATALOG:
            self._preview_style["set"] = "none"
        self._selected_tab = self.CATEGORIES[0][1]
        self._tab_btns = {}
        self._item_btns = {}
        self._from_graduate = False

        self._build_ui()
        self._rebuild_item_grid()

    def _build_ui(self):
        # --- [영역 1] 상단 컬렉션 보너스 & 졸업 요원 스펙 미리보기 ---
        self._bonus_lbl = tk.Label(
            self, text="", font=("Malgun Gothic", 9, "bold"), bg="#FFF8DC", fg="#C71585"
        )
        self._bonus_lbl.pack(pady=(6, 1))

        self._agent_lbl = tk.Label(
            self, text="", font=("Malgun Gothic", 8, "bold"),
            bg="#F3E5F5", fg="#4A148C", relief=tk.GROOVE, bd=1, padx=6, pady=2
        )
        self._agent_lbl.pack(fill=tk.X, padx=14, pady=(1, 2))

        # --- [영역 2] 중앙 고양이 미리보기 캔버스 ---
        preview_frame = tk.Frame(
            self, bg="#FFF8DC", bd=2, relief=tk.GROOVE, padx=4, pady=2)
        preview_frame.pack(pady=(2, 4))

        self._preview_canvas = CatCanvas(
            preview_frame, width=280, height=165, bg="#FFF8DC")
        self._preview_canvas.OFFSET_X = -6
        self._preview_canvas.OFFSET_Y = 18
        self._preview_canvas.draw_ugly_cat()
        self._preview_canvas.pack()

        # --- [영역 3] 카테고리 탭 & 파츠 선택 그리드 ---
        tab_frame = tk.Frame(self, bg="#FFF8DC")
        tab_frame.pack(fill=tk.X, padx=14, pady=(2, 4))

        for idx, (cat_label, cat_key) in enumerate(self.CATEGORIES):
            btn = tk.Button(
                tab_frame, text=cat_label, font=("Malgun Gothic", 8, "bold"),
                relief=tk.GROOVE, pady=3, cursor="hand2",
                command=lambda k=cat_key: self._select_tab(k)
            )
            btn.grid(row=idx // 5, column=idx %
                     5, padx=2, pady=2, sticky="nsew")
            self._tab_btns[cat_key] = btn

        for c in range(5):
            tab_frame.columnconfigure(c, weight=1, uniform="tab_col")

        self._items_box = tk.LabelFrame(
            self, text=" 파츠 선택 ", font=("Malgun Gothic", 9, "bold"),
            bg="#FFF8DC", fg="#5C3317", padx=6, pady=4
        )
        self._items_box.pack(fill=tk.BOTH, expand=True, padx=14, pady=2)

        self._grid_container = tk.Frame(self._items_box, bg="#FFF8DC")
        self._grid_container.pack(fill=tk.BOTH, expand=True)

        # --- [영역 4] 하단 볼터치 토글 · 초기화 · 장착 확정 & 메인 복귀 ---
        util_frame = tk.Frame(self, bg="#FFF8DC")
        util_frame.pack(fill=tk.X, padx=14, pady=(3, 2))

        self._blush_var = tk.BooleanVar(
            value=self._preview_style.get("blush", True))
        self._chk_blush = tk.Checkbutton(
            util_frame, text="😊 발그레 볼터치 적용 (무료)", variable=self._blush_var,
            font=("Malgun Gothic", 8, "bold"), bg="#FFF8DC", fg="#5C3317",
            activebackground="#FFF8DC", cursor="hand2", command=self._on_blush_toggle
        )
        self._chk_blush.pack(side=tk.LEFT)

        tk.Button(
            util_frame, text="↺ 원래대로", font=("Malgun Gothic", 8),
            bg="#E6E6FA", fg="#333333", relief=tk.GROOVE, cursor="hand2",
            command=self._reset_preview
        ).pack(side=tk.RIGHT)

        bottom_frame = tk.Frame(self, bg="#FFF8DC")
        bottom_frame.pack(fill=tk.X, padx=14, pady=(3, 10))

        self._btn_confirm = tk.Button(
            bottom_frame, text="✔ 장착 완료", font=("Malgun Gothic", 9, "bold"),
            bg="#32CD32", fg="#FFFFFF", height=2, cursor="hand2", command=self._confirm_action
        )
        self._btn_confirm.pack(side=tk.LEFT, fill=tk.X,
                               expand=True, padx=(0, 6))

        self._btn_back = tk.Button(
            bottom_frame, text="🔙 메인", font=("Malgun Gothic", 9, "bold"),
            bg="#708090", fg="#FFFFFF", width=12, height=2, cursor="hand2",
            command=self._on_back_click
        )
        self._btn_back.pack(side=tk.RIGHT)
    # ------------------------------------------
    # 2. 탭 · 파츠 그리드 제어 & 프리뷰 조작
    # ------------------------------------------

    def reset_to_current(self):
        self._preview_style = dict(self.data.cat_style)
        self._preview_style.setdefault("set", "none")
        if "set" not in STYLE_CATALOG:
            self._preview_style["set"] = "none"
        self._blush_var.set(self._preview_style.get("blush", True))
        self._preview_canvas.customize(**self._preview_style)

    def _select_tab(self, cat_key):
        if self._preview_style.get("set", "none") != "none" and cat_key in self.LOCKED_ON_SET:
            return
        if self._selected_tab == cat_key:
            return
        self._selected_tab = cat_key
        self._rebuild_item_grid()
        self.update_ui()

    def _rebuild_item_grid(self):
        for widget in self._grid_container.winfo_children():
            widget.destroy()
        self._item_btns.clear()

        tab_title = dict((k, t)
                         for t, k in self.CATEGORIES).get(self._selected_tab, "")
        self._items_box.config(text=f" {tab_title} 파츠 선택 ")

        items = STYLE_CATALOG[self._selected_tab]
        for idx, (item_key, (label, _, _)) in enumerate(items.items()):
            btn = tk.Button(
                self._grid_container, text=label, font=("Malgun Gothic", 8),
                relief=tk.GROOVE, cursor="hand2",
                command=lambda c=self._selected_tab, i=item_key: self._on_select(
                    c, i)
            )
            btn.grid(row=idx // 3, column=idx %
                     3, padx=3, pady=3, sticky="nsew")
            self._item_btns[(self._selected_tab, item_key)] = (btn, label)

        for c in range(3):
            self._grid_container.columnconfigure(
                c, weight=1, uniform="item_col")
        for r in range(4):
            self._grid_container.rowconfigure(r, weight=1, uniform="item_row")

    def _on_select(self, category, item_key):
        if self._preview_style.get("set", "none") != "none" and category in self.LOCKED_ON_SET:
            return
        self._preview_style[category] = item_key
        if category == "set" and item_key != "none" and self._selected_tab in self.LOCKED_ON_SET:
            self._selected_tab = "set"  # 세트를 고를 수 있다는 건 카탈로그에 세트가 있다는 뜻
            self._rebuild_item_grid()
        self._preview_canvas.customize(**self._preview_style)
        self.update_ui()

    def _on_blush_toggle(self):
        if self._preview_style.get("set", "none") != "none":
            self._blush_var.set(self._preview_style.get("blush", True))
            return
        val = self._blush_var.get()
        self._preview_style["blush"] = val
        self._preview_canvas.customize(**self._preview_style)
        self.controller.handle_update_cat_style(blush=val)

    def _reset_preview(self):
        self.reset_to_current()
        self.update_ui()

    def _confirm_action(self):
        self.controller.handle_apply_outfit(dict(self._preview_style))
        self.update_ui()

    def _on_back_click(self):
        if self._from_graduate:
            self.controller.show_main_screen()
            self.controller.handle_graduate()
        else:
            self.controller.show_main_screen()

    # ------------------------------------------
    # 3. UI 실시간 갱신
    # ------------------------------------------
    def _refresh_item_buttons(self):
        """파츠 버튼마다 장착중 / 보유 / 미보유(가격) / 업적 잠김 상태를 색과 표시로 구분한다."""
        def fmt_pct(b):
            val = round(b * 100, 1)
            return f"{int(val)}%" if val.is_integer() else f"{val}%"

        for (cat_key, item_key), (btn, base_label) in self._item_btns.items():
            price, bonus = self.data.get_style_info(cat_key, item_key)
            owned = (price == 0) or item_key in self.data.unlocked_styles.get(cat_key, [])
            equipped = self.data.cat_style.get(cat_key, "none") == item_key
            previewing = self._preview_style.get(cat_key, "none") == item_key
            hidden_item = (price < 0)
            bonus_tag = f" +{fmt_pct(bonus)}" if bonus > 0 else ""
            relief = tk.SUNKEN if previewing else tk.RAISED

            if equipped:
                # 장착중: 진한 분홍 + 굵게
                text, bg, fg = f"✔ {base_label}\n장착중{bonus_tag}", "#FF8FAB", "#7A0019"
                font = ("Malgun Gothic", 8, "bold")
            elif owned:
                # 보유: 초록
                mark = "👀 " if previewing else ""
                text = f"{mark}{base_label}\n보유{bonus_tag}"
                bg, fg = ("#A5D6A7" if previewing else "#E8F5E9"), "#1B5E20"
                font = ("Malgun Gothic", 8, "bold")
            elif hidden_item:
                # 업적 잠김: 회색 + 자물쇠 (비밀 업적이면 이름 숨김)
                ach = HIDDEN_ITEM_ACHIEVEMENTS.get((cat_key, item_key), {})
                name = "???" if ach.get("secret") else base_label
                mark = "👀 " if previewing else "🔒 "
                text, bg, fg = f"{mark}{name}\n업적 해금{bonus_tag}", "#D9D9D9", "#666666"
                font = ("Malgun Gothic", 8)
            else:
                # 미보유: 가격 표시, 살 수 있으면 노랑 / 부족하면 연회색
                can_afford = self.data.churu >= price
                mark = "👀 " if previewing else "💰 "
                text = f"{mark}{base_label}\n{format_number(price)}{bonus_tag}"
                if previewing:
                    bg, fg = "#FFE58F", "#7A4A00"
                else:
                    bg, fg = ("#FFF8C5", "#7A4A00") if can_afford else ("#F2F2F2", "#9E9E9E")
                font = ("Malgun Gothic", 8, "bold" if previewing else "normal")

            btn.config(text=text, bg=bg, fg=fg, activebackground=bg,
                       activeforeground=fg, font=font, relief=relief)

    def set_graduate_mode(self, is_graduate=False):
        self._from_graduate = bool(is_graduate)

    def update_ui(self):
        is_set_active = (self._preview_style.get("set", "none") != "none")
        for cat_key, btn in self._tab_btns.items():
            if is_set_active and cat_key in self.LOCKED_ON_SET:
                btn.config(state=tk.DISABLED, bg="#E0E0E0",
                           fg="#999999", relief=tk.GROOVE)
            elif cat_key == self._selected_tab:
                btn.config(state=tk.NORMAL, bg="#FFB6C1",
                           fg="#8B0000", relief=tk.SUNKEN)
            else:
                btn.config(state=tk.NORMAL, bg="#FFE4C4",
                           fg="#5C3317", relief=tk.GROOVE)

        self._chk_blush.config(
            state=tk.DISABLED if is_set_active else tk.NORMAL)

        self._refresh_item_buttons()

        is_hard_agent = (
            self.data.active_mode == "hard" and self.data.get_hard_leader() is not None
        )
        show_agent_bar = self._from_graduate or is_hard_agent

        owned_cnt, bonus_ratio = self.data.get_style_collection_bonus()
        total_collectible = sum(
            1 for items in STYLE_CATALOG.values() for (_, p, _) in items.values() if p != 0
        )
        self._bonus_lbl.config(
            text=f"✨ 컬렉션 보너스: +{int(round(bonus_ratio * 100))}% 생산력 ({owned_cnt}/{total_collectible}개 · 보유만 해도 영구 합산!) ✨"
        )

        if show_agent_bar:
            traits = evaluate_agent_traits(self._preview_style)
            cut_pct = int(round((traits["pat_cut"] + traits["hat_cut"]) * 100))
            if is_hard_agent:
                leader = self.data.get_hard_leader()
                restyle_cost = self.data.get_agent_restyle_cost(leader)
                cost_tag = "첫 1회 무료" if restyle_cost == 0 else f"변경비 {format_number(restyle_cost)}"
                agent_txt = f"🕵️ [{leader['name']}] 능력: {traits['specialty']} · 단축[-{cut_pct}%] ({cost_tag})"
            else:
                agent_txt = f"🕵️ 졸업 시 요원 능력: 털색[{traits['specialty']}] · 무늬/모자 파견단축[-{cut_pct}%]"

            self._agent_lbl.config(text=agent_txt)
            if not self._agent_lbl.winfo_ismapped():
                self._agent_lbl.pack(
                    fill=tk.X, padx=14, pady=(1, 2), after=self._bonus_lbl
                )
        elif self._agent_lbl.winfo_ismapped():
            self._agent_lbl.pack_forget()

        if self._from_graduate:
            self._btn_back.config(
                text="🎓 졸업 진행", bg="#8A2BE2", fg="#FFFFFF")
        else:
            self._btn_back.config(
                text="🔙 메인", bg="#708090", fg="#FFFFFF")

        unowned_paid, locked_ach_msgs = [], []
        for cat, item_key in self._preview_style.items():
            if cat == "blush" or cat not in STYLE_CATALOG:
                continue
            if item_key not in self.data.unlocked_styles.get(cat, []):
                name, price, _ = STYLE_CATALOG[cat][item_key]
                if price < 0:
                    ach_title = next(
                        (a["name"] for a in ACHIEVEMENTS if a["reward"] == (cat, item_key)), "히든 업적")
                    locked_ach_msgs.append(
                        f"[{name}] → '{ach_title}' 업적 달성 필요")
                else:
                    unowned_paid.append((cat, item_key, name, price))

        has_diff = any(self._preview_style.get(
            k) != self.data.cat_style.get(k) for k in self._preview_style)
        restyle_cost = (
            self.data.get_agent_restyle_cost() if (is_hard_agent and has_diff) else 0
        )

        if locked_ach_msgs:
            self._btn_confirm.config(
                text=f"🔒 {locked_ach_msgs[0]}", bg="#A9A9A9", fg="#FFFFFF", state=tk.DISABLED)
        elif unowned_paid or restyle_cost > 0:
            total_cost = sum(p for _, _, _, p in unowned_paid) + restyle_cost
            can_buy = (self.data.churu >= total_cost)
            label_prefix = "💰 구매 & 요원 리스타일" if (unowned_paid and restyle_cost > 0) else (
                "💰 요원 외형 변경" if restyle_cost > 0 else "💰 일괄 구매 & 장착"
            )
            self._btn_confirm.config(
                text=f"{label_prefix} ({format_number(total_cost)} 츄르)",
                bg="#FFD700" if can_buy else "#D3D3D3", fg="#8B4513" if can_buy else "#777777",
                state=tk.NORMAL if can_buy else tk.DISABLED
            )
        else:
            if has_diff:
                free_tag = " (첫 1회 무료!)" if is_hard_agent else ""
                self._btn_confirm.config(
                    text=f"✔ 선택한 스타일로 장착 완료{free_tag}", bg="#32CD32", fg="#FFFFFF", state=tk.NORMAL)
            else:
                self._btn_confirm.config(
                    text="✔ 현재 장착 중인 스타일", bg="#90EE90", fg="#006400", state=tk.DISABLED)


# ==============================================================================
# [SCREEN 2] 업적 도감 (AchievementScreen)
# ==============================================================================


class AchievementScreen(tk.Frame):
    """업적 도감 메인 스크린 (진행 중 필터 + [✅ 완료] 전용 탭 + 누적 보너스 요약)"""

    # ------------------------------------------
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ------------------------------------------
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FFF8DC")
        self.controller = controller
        self.data = controller.data

        self._selected_tab = "전체"
        self._tab_buttons = {}
        self._ach_labels = {}
        self._last_done_count = -1

        self._build_ui()

    def _build_ui(self):
        # --- [영역 1] 상단 달성 현황 & 업적 누적 보너스 요약 ---
        self._summary_lbl = tk.Label(
            self, text="", font=("Malgun Gothic", 9, "bold"),
            bg="#FFF8DC", fg="#8B4513", justify=tk.CENTER, wraplength=410
        )
        self._summary_lbl.pack(pady=(10, 4))

        # --- [영역 2] 카테고리 탭 ([전체], [✅ 완료], 각 카테고리) ---
        tab_frame = tk.Frame(self, bg="#FFF8DC")
        tab_frame.pack(fill=tk.X, padx=12, pady=(0, 6))

        categories = ["전체", "✅ 완료"]
        for ach in ACHIEVEMENTS:
            if ach["category"] not in categories:
                categories.append(ach["category"])

        for idx, cat in enumerate(categories):
            btn = tk.Button(
                tab_frame, text=cat, font=("Malgun Gothic", 8, "bold"),
                relief=tk.GROOVE, cursor="hand2", pady=3, command=lambda c=cat: self._select_tab(c)
            )
            btn.grid(row=idx // 5, column=idx %
                     5, padx=2, pady=2, sticky="nsew")
            self._tab_buttons[cat] = btn

        for c in range(5):
            tab_frame.columnconfigure(c, weight=1, uniform="ach_tab")

        # --- [영역 3] 중앙 업적 카드 스크롤 뷰 ---
        container = tk.Frame(self, bg="#FFF8DC")
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=(2, 6))

        self._canvas = tk.Canvas(container, bg="#FFF8DC", highlightthickness=0)
        scrollbar = tk.Scrollbar(
            container, orient="vertical", command=self._canvas.yview)
        self._scroll_frame = tk.Frame(self._canvas, bg="#FFF8DC")

        self._scroll_frame.bind("<Configure>", lambda e: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas_win = self._canvas.create_window(
            (0, 0), window=self._scroll_frame, anchor="nw")
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(
            self._canvas_win, width=e.width))
        self._canvas.configure(yscrollcommand=scrollbar.set)

        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._canvas.bind("<MouseWheel>", self._on_mousewheel)
        self._scroll_frame.bind("<MouseWheel>", self._on_mousewheel)

        # --- [영역 4] 하단 메인 복귀 버튼 ---
        tk.Button(
            self, text="🔙 메인 화면으로 돌아가기", font=("Malgun Gothic", 10, "bold"),
            bg="#708090", fg="#FFFFFF", height=2, cursor="hand2",
            command=self.controller.show_main_screen
        ).pack(fill=tk.X, padx=14, pady=(4, 12))

        self._rebuild_cards()

    # ------------------------------------------
    # 2. 스크롤 · 탭 선택 · 카드 재구성 · UI 갱신
    # ------------------------------------------
    def _on_mousewheel(self, event):
        if self.winfo_ismapped() and self._canvas.winfo_exists() and self._canvas.yview() != (0.0, 1.0):
            self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _select_tab(self, category):
        if self._selected_tab == category:
            return
        self._selected_tab = category
        self._canvas.yview_moveto(0.0)
        self._rebuild_cards()
        self.update_ui()

    def _rebuild_cards(self):
        for widget in self._scroll_frame.winfo_children():
            widget.destroy()
        self._ach_labels.clear()

        unlocked = self.data.unlocked_achievements
        if self._selected_tab == "✅ 완료":
            filtered = [ach for ach in ACHIEVEMENTS if ach["id"] in unlocked]
        elif self._selected_tab == "전체":
            filtered = [
                ach for ach in ACHIEVEMENTS if ach["id"] not in unlocked]
        else:
            filtered = [
                ach for ach in ACHIEVEMENTS
                if ach["category"] == self._selected_tab and ach["id"] not in unlocked
            ]

        if not filtered:
            empty_msg = (
                "아직 달성한 업적이 없습니다. 첫 업적에 도전해 보세요!"
                if self._selected_tab == "✅ 완료"
                else "🎉 이 분류의 모든 업적을 달성했습니다! ([✅ 완료] 탭에서 확인 가능)"
            )
            lbl_empty = tk.Label(
                self._scroll_frame, text=empty_msg, font=(
                    "Malgun Gothic", 9, "bold"),
                bg="#FFFFFF", fg="#2E8B57", pady=30, relief=tk.GROOVE, bd=1
            )
            lbl_empty.pack(fill=tk.X, padx=(2, 6), pady=6)
        else:
            for ach in filtered:
                lbl = tk.Label(
                    self._scroll_frame, text="", font=("Malgun Gothic", 8),
                    bg="#FFFFFF", fg="#555555", anchor="w", justify=tk.LEFT,
                    wraplength=375, padx=10, pady=6, relief=tk.GROOVE, bd=1
                )
                lbl.pack(fill=tk.X, padx=(2, 6), pady=3)
                lbl.bind("<MouseWheel>", self._on_mousewheel)
                self._ach_labels[ach["id"]] = lbl

        self._scroll_frame.update_idletasks()
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def update_ui(self):
        total_cnt = len(ACHIEVEMENTS)
        done_cnt = len(self.data.unlocked_achievements)

        if done_cnt != self._last_done_count:
            self._last_done_count = done_cnt
            self._rebuild_cards()

        bonuses = self.data.get_achievement_stat_bonuses()
        stat_names = [
            ("prod", "생산"), ("click", "클릭"), ("gacha", "가챠"),
            ("stealth", "스텔스"), ("tray", "트레이"), ("offline", "오프라인"),
        ]
        active_parts = [
            f"{kor} +{int(round(bonuses[k] * 100))}%"
            for k, kor in stat_names if bonuses.get(k, 0) > 0
        ]
        bonus_line = f"✨ 누적 업적 버프: {' · '.join(active_parts)}" if active_parts else "✨ 누적 업적 버프: 없음 (업적 달성 시 영구 적용)"

        self._summary_lbl.config(
            text=f"🏆 업적 달성 현황: {done_cnt} / {total_cnt}개 완료\n{bonus_line}"
        )

        for cat, btn in self._tab_buttons.items():
            if cat == self._selected_tab:
                btn.config(
                    bg="#90EE90" if cat == "✅ 완료" else "#FFB6C1",
                    fg="#006400" if cat == "✅ 완료" else "#8B0000",
                    relief=tk.SUNKEN
                )
            else:
                btn.config(
                    bg="#E8F5E9" if cat == "✅ 완료" else "#FFE4C4",
                    fg="#2E8B57" if cat == "✅ 완료" else "#5C3317",
                    relief=tk.GROOVE
                )

        for ach in ACHIEVEMENTS:
            lbl = self._ach_labels.get(ach["id"])
            if not lbl:
                continue

            done = ach["id"] in self.data.unlocked_achievements
            if ach.get("secret", False) and not done:
                lbl.config(
                    text=(
                        f"[{ach['category']}] ???   (🔒 비밀 업적)\n"
                        f"• 조건: ???\n"
                        f"• 🎁 보상: ???"
                    ),
                    font=("Malgun Gothic", 8, "normal"),
                    bg="#F5F5F5", fg="#777777"
                )
                continue

            cur = self.data.stats.get(ach["stat"], 0)
            prog = f"{int(cur // 60)}/{int(ach['goal'] // 60)}분" if "seconds" in ach[
                "stat"] else f"{format_number(min(cur, ach['goal']))}/{format_number(ach['goal'])}"
            status_txt = "✅ 완료" if done else f"🔒 {prog}"
            reward_txt = format_achievement_reward(ach, short=False)
            lbl.config(
                text=(
                    f"[{ach['category']}] {ach['name']}   ({status_txt})\n"
                    f"• 조건: {ach['desc']}\n"
                    f"• 🎁 보상: {reward_txt}"
                ),
                font=("Malgun Gothic", 8, "bold" if done else "normal"),
                bg="#E8F5E9" if done else "#FFFFFF",
                fg="#2E8B57" if done else "#444444"
            )

# ==============================================================================
# [SCREEN 3] 공용 환생 스킬 트리 (SkillTreeScreen)
# ==============================================================================


class SkillTreeScreen(tk.Frame):
    """공용 환생 스킬 트리 메인 스크린"""

    # ------------------------------------------
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ------------------------------------------
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FFF8DC")
        self.controller = controller
        self.data = controller.data

        self._selected_branch = "system"
        self._tab_btns = {}
        self._node_widgets = {}

        self._build_ui()

    def _build_ui(self):
        # --- [영역 1] 상단 보유 SP & 3대 계열 탭 ---
        self._header_frame = tk.Frame(self, bg="#FFF8DC")
        self._header_frame.pack(fill=tk.X, padx=14, pady=(12, 4))

        self._lbl_sp = tk.Label(
            self._header_frame, text="", font=("Malgun Gothic", 11, "bold"))
        self._lbl_sp.pack()

        self._lbl_sub = tk.Label(
            self._header_frame, text="※ 환생 단계 최초 돌파(+1 SP) · 첫 졸업(+3 SP)으로 획득 | 모든 모드 공용 적용",
            font=("Malgun Gothic", 8)
        )
        self._lbl_sub.pack(pady=(2, 0))

        self._tab_frame = tk.Frame(self, bg="#FFF8DC")
        self._tab_frame.pack(fill=tk.X, padx=14, pady=(6, 4))

        for idx, (b_key, b_info) in enumerate(REBIRTH_SKILL_TREE.items()):
            btn = tk.Button(
                self._tab_frame, text=b_info["title"], font=(
                    "Malgun Gothic", 9, "bold"),
                relief=tk.GROOVE, pady=4, cursor="hand2", command=lambda k=b_key: self._select_branch(k)
            )
            btn.grid(row=0, column=idx, padx=3, sticky="nsew")
            self._tab_btns[b_key] = btn
            self._tab_frame.columnconfigure(idx, weight=1, uniform="sp_tab")

        self._lbl_branch_desc = tk.Label(
            self, text="", font=("Malgun Gothic", 8, "bold"))
        self._lbl_branch_desc.pack(pady=(2, 4))

        # --- [영역 2] 중앙 스킬 노드 카드 리스트 ---
        self._nodes_frame = tk.Frame(self, bg="#FFF8DC")
        self._nodes_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=2)

        # --- [영역 3] 하단 포인트 초기화 & 메인 복귀 ---
        self._bottom_frame = tk.Frame(self, bg="#FFF8DC")
        self._bottom_frame.pack(fill=tk.X, padx=14, pady=(6, 12))

        self._btn_reset = tk.Button(
            self._bottom_frame, text="🔄 포인트 초기화 (무료)", font=("Malgun Gothic", 9, "bold"),
            relief=tk.GROOVE, height=2, cursor="hand2", command=self._on_reset_skills
        )
        self._btn_reset.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        tk.Button(
            self._bottom_frame, text="🔙 메인", font=("Malgun Gothic", 9, "bold"),
            bg="#708090", fg="#FFFFFF", width=10, height=2, cursor="hand2",
            command=self.controller.show_main_screen
        ).pack(side=tk.RIGHT)

        self._rebuild_nodes()

    # ------------------------------------------
    # 2. 계열 전환 · 스킬 투자 · UI 갱신
    # ------------------------------------------
    def _select_branch(self, branch_key):
        if self._selected_branch == branch_key:
            return
        self._selected_branch = branch_key
        self._rebuild_nodes()
        self.update_ui()

    def _rebuild_nodes(self):
        for w in self._nodes_frame.winfo_children():
            w.destroy()
        self._node_widgets.clear()

        for sk in REBIRTH_SKILL_TREE[self._selected_branch]["skills"]:
            card = tk.Frame(self._nodes_frame, relief=tk.GROOVE,
                            bd=2, padx=10, pady=7)
            card.pack(fill=tk.X, pady=4)

            top_row = tk.Frame(card)
            top_row.pack(fill=tk.X)

            lbl_title = tk.Label(top_row, text="", font=(
                "Malgun Gothic", 9, "bold"), anchor="w")
            lbl_title.pack(side=tk.LEFT, fill=tk.X, expand=True)

            btn_up = tk.Button(
                top_row, text="", font=("Malgun Gothic", 8, "bold"), width=12, cursor="hand2",
                command=lambda sid=sk["id"]: self._on_upgrade_skill(sid)
            )
            btn_up.pack(side=tk.RIGHT)

            lbl_desc = tk.Label(card, text=sk["desc"], font=(
                "Malgun Gothic", 8), anchor="w", justify=tk.LEFT, wraplength=390)
            lbl_desc.pack(fill=tk.X, pady=(3, 0))

            lbl_req = tk.Label(card, text="", font=(
                "Malgun Gothic", 8, "bold"), anchor="w")
            lbl_req.pack(fill=tk.X, pady=(2, 0))

            self._node_widgets[sk["id"]] = (
                card, top_row, lbl_title, btn_up, lbl_desc, lbl_req)

    def _on_upgrade_skill(self, skill_id):
        if self.data.upgrade_skill(skill_id) == "success":
            self.controller.update_ui_display()

    def _on_reset_skills(self):
        if self.data.get_total_spent_sp() > 0 and messagebox.askyesno("스킬 초기화", "투자한 모든 스킬 포인트를 무료로 회수할까요?"):
            self.data.reset_skills()
            self.controller.update_ui_display()

    def update_ui(self):
        is_hard = (self.data.active_mode == "hard")
        bg = "#1E222D" if is_hard else "#FFF8DC"
        card_bg = "#282E3D" if is_hard else "#FFFFFF"
        fg_main = "#F0F4F8" if is_hard else "#5C3317"
        fg_sub = "#A0AEC0" if is_hard else "#666666"

        for f in (self, self._header_frame, self._tab_frame, self._nodes_frame, self._bottom_frame):
            f.configure(bg=bg)

        spent = self.data.get_total_spent_sp()
        self._lbl_sp.config(
            text=f"🌟 보유 스킬 포인트: {self.data.skill_points} SP (누적 투자: {spent} SP)",
            bg=bg, fg="#FFD700" if is_hard else "#8A2BE2"
        )
        self._lbl_sub.config(bg=bg, fg=fg_sub)

        branch_info = REBIRTH_SKILL_TREE[self._selected_branch]
        self._lbl_branch_desc.config(
            text=branch_info["desc"], bg=bg, fg="#63B3ED" if is_hard else "#8B4513")

        for b_key, btn in self._tab_btns.items():
            if b_key == self._selected_branch:
                btn.config(bg="#4B0082" if is_hard else "#FFB6C1",
                           fg="#FFFFFF" if is_hard else "#8B0000", relief=tk.SUNKEN)
            else:
                btn.config(bg="#2D3748" if is_hard else "#FFE4C4",
                           fg="#E2E8F0" if is_hard else "#5C3317", relief=tk.GROOVE)

        for sk in branch_info["skills"]:
            widgets = self._node_widgets.get(sk["id"])
            if not widgets:
                continue
            card, top_row, lbl_title, btn_up, lbl_desc, lbl_req = widgets
            cur_lv = self.data.get_skill_level(sk["id"])
            _, reason = self.data.can_upgrade_skill(sk["id"])

            c_bg = (
                "#1F3A2E" if is_hard else "#E8F5E9") if cur_lv >= sk["max_lv"] else card_bg
            card.configure(bg=c_bg)
            top_row.configure(bg=c_bg)
            lbl_title.config(text=f"{sk['name']}  [Lv.{cur_lv}/{sk['max_lv']}]",
                             bg=c_bg, fg="#FFD700" if (is_hard and cur_lv > 0) else fg_main)
            cur_val = format_skill_value(sk, self.data.get_skill_effect(sk["id"])) if cur_lv > 0 else "없음"
            if cur_lv < sk["max_lv"]:
                nxt = format_skill_value(sk, self.data.get_skill_effect(sk["id"], cur_lv + 1))
                prog = f"▶ 현재 {cur_val}  →  다음 Lv.{cur_lv + 1}: {nxt}"
            else:
                prog = f"▶ 현재 {cur_val} (최대)"
            lbl_desc.config(text=f"{sk['desc']}\n{prog}", bg=c_bg, fg=fg_sub)

            req = sk.get("req")
            if req:
                req_sk = SKILL_NODE_MAP[req[0]]
                req_met = self.data.get_skill_level(req[0]) >= req[1]
                lbl_req.config(
                    text=f"{'✔' if req_met else '🔒'} 선행 조건: [{req_sk['name']}] Lv.{req[1]}", bg=c_bg, fg="#48BB78" if req_met else "#E53E3E")
            else:
                lbl_req.config(text="✔ 기본 개방 스킬", bg=c_bg, fg="#48BB78")

            if reason == "max_lv":
                btn_up.config(text="MAX 달성", bg="#2E8B57",
                              fg="#FFFFFF", state=tk.DISABLED)
            elif reason == "req_locked":
                btn_up.config(text="🔒 잠김", bg="#718090",
                              fg="#FFFFFF", state=tk.DISABLED)
            elif reason == "no_sp":
                btn_up.config(
                    text=f"강화 ({self.data.get_skill_next_cost(sk['id'])} SP)", bg="#A0AEC0", fg="#FFFFFF", state=tk.DISABLED)
            else:
                btn_up.config(
                    text=f"⬆ 강화 ({self.data.get_skill_next_cost(sk['id'])} SP)", bg="#8A2BE2", fg="#FFFFFF", state=tk.NORMAL)

        self._btn_reset.config(bg="#C53030" if spent > 0 else "#A0AEC0",
                               fg="#FFFFFF", state=tk.NORMAL if spent > 0 else tk.DISABLED)
# ==============================================================================
# [SCREEN 4] 비밀 아지트 작전 지휘실 (SecretMissionScreen)
# ==============================================================================


class SecretMissionScreen(tk.Frame):
    """비밀 아지트 작전 지휘실 메인 스크린 (작전 / 암호 / 감정 / 유물 / 편성)"""

    # ------------------------------------------
    # 1. 초기화 & 상·하단 공용 프레임 배치
    # ------------------------------------------
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#1E222D")
        self.controller = controller
        self.data = controller.data

        self._selected_tab = "mission"
        self._tab_btns = {}
        self._timer_labels = []

        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self, bg="#1E222D")
        header.pack(fill=tk.X, padx=12, pady=(10, 4))

        tk.Label(header, text="🌐 비밀 아지트 작전 지휘실", font=(
            "Malgun Gothic", 11, "bold"), bg="#1E222D", fg="#FFD700").pack()
        tk.Label(header, text="※ 소대 파견 · 밀수품 감정 · 비밀 유물 도감 & 현장 요원 편성", font=(
            "Malgun Gothic", 8), bg="#1E222D", fg="#A0AEC0").pack(pady=(2, 0))

        tab_frame = tk.Frame(self, bg="#1E222D")
        tab_frame.pack(fill=tk.X, padx=12, pady=(6, 4))

        tabs = [("mission", "🚀 작전"), ("crate", "📦 감정"),
                ("relic", "🏺 유물"), ("roster", "🎖️ 편성")]
        for idx, (t_key, t_label) in enumerate(tabs):
            btn = tk.Button(tab_frame, text=t_label, font=("Malgun Gothic", 8, "bold"),
                            pady=4, cursor="hand2", command=lambda k=t_key: self._switch_tab(k))
            btn.grid(row=0, column=idx, padx=2, sticky="nsew")
            self._tab_btns[t_key] = btn
            tab_frame.columnconfigure(idx, weight=1, uniform="op_tab")

        self._body = tk.Frame(self, bg="#1E222D")
        self._body.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        bottom = tk.Frame(self, bg="#1E222D")
        bottom.pack(fill=tk.X, padx=12, pady=(4, 12))

        tk.Button(bottom, text="🔙 메인 화면으로 돌아가기", font=("Malgun Gothic", 10, "bold"), bg="#4A5568",
                  fg="#FFFFFF", height=2, cursor="hand2", command=self.controller.show_main_screen).pack(fill=tk.X)

    def _switch_tab(self, tab_key):
        if self._selected_tab != tab_key:
            self._selected_tab = tab_key
            self.refresh()

    def update_ui(self):
        if self._selected_tab != "mission":
            return
        now = time.time()
        for end_time, lbl in self._timer_labels:
            if not lbl.winfo_exists():
                continue
            rem = max(0, int(end_time - now))
            if rem <= 0:
                self.refresh()
                return
            hh, rem_s = divmod(rem, 3600)
            mm, ss = divmod(rem_s, 60)
            lbl.config(text=f"⏳ {hh:02d}:{mm:02d}:{ss:02d}")

    def refresh(self):
        self._timer_labels = []
        total_crates = sum(self.data.mystery_crates.values())

        self._tab_btns["crate"].config(
            text=f"📦 감정({total_crates})" if total_crates > 0 else "📦 감정")
        self._tab_btns["relic"].config(
            text=f"🏺 유물({len(self.data.relics)}/{len(SECRET_RELICS)})")

        for k, btn in self._tab_btns.items():
            btn.config(bg="#4B0082" if k == self._selected_tab else "#2D3748", fg="#FFFFFF" if k ==
                       self._selected_tab else "#E2E8F0", relief=tk.SUNKEN if k == self._selected_tab else tk.GROOVE)

        for w in self._body.winfo_children():
            w.destroy()

        render_map = {
            "mission": self._render_mission_tab,
            "crate": self._render_crate_tab,
            "relic": self._render_relic_tab,
            "roster": self._render_roster_tab,
        }
        render_map[self._selected_tab]()

    # ------------------------------------------
    # 2. [탭 1] 비밀 작전 파견 렌더링 & 핸들러
    # ------------------------------------------
    def _render_mission_tab(self):
        active_box = tk.LabelFrame(
            self._body, text=f"📡 진행 중인 소대 작전 ({len(self.data.active_missions)}/{MAX_CONCURRENT_MISSIONS}팀)",
            font=("Malgun Gothic", 9, "bold"), bg="#252B3B", fg="#63B3ED", padx=8, pady=5
        )
        active_box.pack(fill=tk.X, pady=(0, 6))

        if not self.data.active_missions:
            tk.Label(active_box, text="현재 파견 중인 작전 팀이 없습니다.", font=(
                "Malgun Gothic", 8), bg="#252B3B", fg="#A0AEC0").pack(pady=3)
        else:
            now = time.time()
            for m in self.data.active_missions:
                names = [self.data.get_agent_by_id(aid)["name"] for aid in m.get(
                    "agent_ids", []) if self.data.get_agent_by_id(aid)]
                rem = max(0, int(m["end_time"] - now))
                row = tk.Frame(active_box, bg="#1E222D", bd=1,
                               relief=tk.GROOVE, padx=6, pady=4)
                row.pack(fill=tk.X, pady=2)
                tk.Label(row, text=f"{m.get('title', '작전')} | {', '.join(names)}", font=(
                    "Malgun Gothic", 8, "bold"), bg="#1E222D", fg="#F0F4F8", anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

                if rem <= 0:
                    tk.Button(row, text="🎁 수령!", font=("Malgun Gothic", 8, "bold"), bg="#38A169", fg="#FFFFFF",
                              cursor="hand2", command=lambda uid=m["uid"]: self._on_claim_mission(uid)).pack(side=tk.RIGHT)
                else:
                    hh, rem_s = divmod(rem, 3600)
                    mm, ss = divmod(rem_s, 60)
                    lbl_rem = tk.Label(row, text=f"⏳ {hh:02d}:{mm:02d}:{ss:02d}", font=(
                        "Malgun Gothic", 8, "bold"), bg="#1E222D", fg="#F6E05E")
                    lbl_rem.pack(side=tk.RIGHT)
                    self._timer_labels.append((m["end_time"], lbl_rem))

        idle_agents = [ag for ag in self.data.graduates if self.data.get_agent_status(
            ag["id"])[0] != "mission"]
        board_hdr = tk.Frame(self._body, bg="#1E222D")
        board_hdr.pack(fill=tk.X, pady=(2, 3))

        tk.Label(board_hdr, text=f"📋 첩보 의뢰판 (파견 가능: {len(idle_agents)}명)", font=(
            "Malgun Gothic", 9, "bold"), bg="#1E222D", fg="#FFD700", anchor="w").pack(side=tk.LEFT)
        reroll_cost = max(100, int(self.data.modes["hard"].cps * 300))
        tk.Button(board_hdr, text=f"🔄 갱신 ({format_number(reroll_cost)})", font=("Malgun Gothic", 8, "bold"), bg="#2D3748",
                  fg="#90CDF4", cursor="hand2", command=lambda: self._on_refresh_board(reroll_cost)).pack(side=tk.RIGHT)

        hard_cps = max(10, self.data.modes["hard"].cps)
        rel_mult = 1.0 + self.data.get_relic_bonuses()["mission_reward"]
        bonus_labels = {"gacha_ticket": "🎟️ 룰렛권",
                        "corp_card": "🎫 강화권", "sp": "🌟 +1 SP"}

        for b_cfg in self.data.mission_board:
            card = tk.Frame(self._body, bg="#282E3D",
                            relief=tk.GROOVE, bd=1, padx=8, pady=5)
            card.pack(fill=tk.X, pady=2)
            top = tk.Frame(card, bg="#282E3D")
            top.pack(fill=tk.X)

            tk.Label(top, text=f"{b_cfg['title']} ({b_cfg['duration_sec'] // 3600}h · [{b_cfg['env_tag']}])", font=(
                "Malgun Gothic", 8, "bold"), bg="#282E3D", fg="#F0F4F8", anchor="w").pack(side=tk.LEFT)
            can_send = (len(self.data.active_missions) <
                        MAX_CONCURRENT_MISSIONS and len(idle_agents) > 0)
            tk.Button(top, text="🚀 편성" if can_send else "불가", font=("Malgun Gothic", 8, "bold"), bg="#805AD5" if can_send else "#4A5568", fg="#FFFFFF",
                      state=tk.NORMAL if can_send else tk.DISABLED, cursor="hand2", command=lambda cfg=b_cfg: self._open_squad_builder(cfg)).pack(side=tk.RIGHT)

            est_reward = format_number(
                hard_cps * 60 * b_cfg["cps_minutes"] * rel_mult)
            tk.Label(card, text=f"요구: {b_cfg['req_specialty']} | {b_cfg['req_synergy_label']}\n확정: {est_reward} 츄르 + 🔐 비밀 금고 | 보너스: 📦상자 · {bonus_labels.get(b_cfg.get('bonus_type'), '')}", font=(
                "Malgun Gothic", 8), bg="#282E3D", fg="#CBD5E0", anchor="w", justify=tk.LEFT).pack(fill=tk.X, pady=(1, 0))

    def _open_squad_builder(self, mission_cfg):
        idle_agents = [ag for ag in self.data.graduates if self.data.get_agent_status(
            ag["id"])[0] != "mission"]
        if not idle_agents:
            return
        dlg = tk.Toplevel(self)
        dlg.title(f"🚀 소대 편성 - {mission_cfg['title']}")
        # 설명서 팝업처럼 메인 창 바로 옆(공간이 없으면 왼쪽)에 띄움
        place_popup_beside_main(dlg, self.controller.root, 440, 600)
        dlg.configure(bg="#1E222D")
        dlg.transient(self.controller.root)
        dlg.grab_set()

        def _esc_to_stealth(event=None):
            if dlg.winfo_exists():
                dlg.destroy()
            self.controller.activate_stealth_mode()
            return "break"
        dlg.bind("<Escape>", _esc_to_stealth)
        # 창이 뜨자마자 키 입력을 받도록 포커스를 가져오고, 스텔스 전환 시 같이 닫히게 등록
        self.controller.main_screen.track_popup(dlg)
        dlg.after(50, dlg.focus_force)

        tk.Label(dlg, text=f"{mission_cfg['title']} (최대 3명 선택)", font=(
            "Malgun Gothic", 10, "bold"), bg="#1E222D", fg="#FFD700").pack(pady=(10, 4))

        # 의뢰 요구 조건 칩
        req_row = tk.Frame(dlg, bg="#1E222D")
        req_row.pack(pady=(0, 6))
        self._chip(req_row, f"🎯 요구 특기: {mission_cfg['req_specialty']}", "#2F855A", "#F0FFF4")
        self._chip(req_row, f"🤝 추천 조합: {mission_cfg['req_synergy_label']}", "#2B6CB0", "#EBF8FF")
        self._chip(req_row, f"⏱ 기본 {mission_cfg['duration_sec'] // 60}분", "#4A5568", "#EDF2F7")

        preview_lbl = tk.Label(dlg, text="", font=("Malgun Gothic", 8, "bold"), bg="#252B3B",
                               fg="#68D391", relief=tk.GROOVE, bd=1, padx=8, pady=6, justify=tk.LEFT, anchor="w")
        preview_lbl.pack(fill=tk.X, padx=14, pady=(0, 6))

        # 요원 카드 목록 (스크롤)
        wrap = tk.Frame(dlg, bg="#1E222D")
        wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=2)
        cv = tk.Canvas(wrap, bg="#1E222D", highlightthickness=0)
        sb = tk.Scrollbar(wrap, orient=tk.VERTICAL, command=cv.yview)
        list_frame = tk.Frame(cv, bg="#1E222D")
        list_frame.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        win = cv.create_window((0, 0), window=list_frame, anchor="nw")
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        dlg.bind("<MouseWheel>", lambda e: cv.yview_scroll(int(-e.delta / 120), "units"))

        selected_ids = []
        cards = {}
        speed_bonus = self.data.get_mission_speed_bonus()
        rel_mult = 1.0 + self.data.get_relic_bonuses()["mission_reward"]
        fur_names = {k: v[0] for k, v in STYLE_CATALOG["fur"].items()}

        def _paint_card(aid):
            card, widgets = cards[aid]
            on = aid in selected_ids
            bg = "#3B3260" if on else "#282E3D"
            card.config(bg=bg, highlightbackground="#FFD700" if on else "#3A4256")
            for w in widgets:
                try:
                    w.config(bg=bg)
                except tk.TclError:
                    pass

        def _update_preview():
            selected = [ag for ag in idle_agents if ag["id"] in selected_ids]
            syn = preview_squad_synergy(mission_cfg, selected, speed_bonus)
            est = format_number(max(
                10, self.data.modes["hard"].cps) * 60 * mission_cfg["cps_minutes"] * syn["reward_mult"] * rel_mult)
            tags_txt = "\n".join(
                f" · {t}" for t in syn["synergy_tags"]) if syn["synergy_tags"] else " · 발동된 시너지 없음"
            preview_lbl.config(
                text=f"등급 [{syn['grade']}]  |  보상 x{syn['reward_mult']:.2f} ({est} 츄르)  |  소요 {syn['final_duration'] // 60}분\n"
                     f"편성 {len(selected)}/3명\n{tags_txt}")
            btn_launch.config(state=tk.NORMAL if 1 <= len(selected) <= 3 else tk.DISABLED)

        def _toggle(aid):
            if aid in selected_ids:
                selected_ids.remove(aid)
            elif len(selected_ids) >= 3:
                messagebox.showwarning(
                    "인원 초과", "소대는 최대 3명까지만 편성할 수 있습니다!", parent=dlg)
                return
            else:
                selected_ids.append(aid)
            _paint_card(aid)
            _update_preview()

        for ag in idle_agents:
            tr = evaluate_agent_traits(ag.get("style", {}))
            aid = ag["id"]
            card = tk.Frame(list_frame, bg="#282E3D", highlightthickness=2,
                            highlightbackground="#3A4256", cursor="hand2")
            card.pack(fill=tk.X, pady=3)
            widgets = []

            mini = CatCanvas(card, width=72, height=56, bg="#141824")
            try:
                mini.customize(**ag.get("style", {}))
            except (ValueError, KeyError):
                pass
            LeaderSelectScreen._center_mini_cat(mini, 72, 56, max_scale=0.35)
            mini.pack(side=tk.LEFT, padx=6, pady=6)

            info = tk.Frame(card, bg="#282E3D")
            info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=6)
            widgets.append(info)

            name_row = tk.Frame(info, bg="#282E3D")
            name_row.pack(fill=tk.X)
            widgets.append(name_row)
            name_lbl = tk.Label(name_row, text=ag["name"], font=("Malgun Gothic", 9, "bold"),
                                bg="#282E3D", fg="#F0F4F8", anchor="w")
            name_lbl.pack(side=tk.LEFT)
            widgets.append(name_lbl)
            if self.data.get_agent_slot(aid):
                self._chip(name_row, "🏢 현장 겸직 · 생산↓", "#744210", "#FEFCBF", side=tk.LEFT, padx=(6, 0))

            chip_row = tk.Frame(info, bg="#282E3D")
            chip_row.pack(fill=tk.X, pady=(3, 0))
            widgets.append(chip_row)
            spec_ok = tr["specialty"] == mission_cfg["req_specialty"]
            self._chip(chip_row, f"{'✔ ' if spec_ok else ''}{tr['specialty']}",
                       "#2F855A" if spec_ok else "#4A5568", "#F0FFF4" if spec_ok else "#E2E8F0", side=tk.LEFT)
            self._chip(chip_row, f"🎨 {fur_names.get(tr['fur'], tr['fur'])}", "#553C9A", "#FAF5FF",
                       side=tk.LEFT, padx=(4, 0))
            cut = int(round((tr["pat_cut"] + tr["hat_cut"]) * 100))
            self._chip(chip_row, f"⏱ -{cut}%", "#2B6CB0", "#EBF8FF", side=tk.LEFT, padx=(4, 0))

            env_lbl = tk.Label(info, text=f"[{tr['pat_env']}] {tr['hat_desc']}", font=("Malgun Gothic", 7),
                               bg="#282E3D", fg="#A0AEC0", anchor="w")
            env_lbl.pack(fill=tk.X, pady=(3, 0))
            widgets.append(env_lbl)

            cards[aid] = (card, widgets)
            for w in [card, mini, info, name_row, name_lbl, chip_row, env_lbl] + list(chip_row.winfo_children()) + list(name_row.winfo_children()):
                w.bind("<Button-1>", lambda e, a=aid: _toggle(a))

        btn_row = tk.Frame(dlg, bg="#1E222D")
        btn_row.pack(fill=tk.X, padx=14, pady=(6, 12))

        def _launch():
            if self.data.start_squad_mission(mission_cfg["board_id"], list(selected_ids)) == "started":
                dlg.destroy()
                self.controller.update_ui_display()
                self.refresh()

        btn_launch = tk.Button(btn_row, text="🚀 소대 출격 확정", font=("Malgun Gothic", 9, "bold"),
                               bg="#805AD5", fg="#FFFFFF", height=2, state=tk.DISABLED, cursor="hand2", command=_launch)
        btn_launch.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        tk.Button(btn_row, text="취소", font=("Malgun Gothic", 9, "bold"), bg="#4A5568", fg="#FFFFFF",
                  width=9, height=2, cursor="hand2", command=dlg.destroy).pack(side=tk.RIGHT)
        _update_preview()

    @staticmethod
    def _chip(parent, text, bg, fg, side=tk.LEFT, padx=(0, 4)):
        """작은 둥근 배지 느낌의 라벨"""
        lbl = tk.Label(parent, text=f" {text} ", font=("Malgun Gothic", 7, "bold"),
                       bg=bg, fg=fg, bd=0, padx=3, pady=1)
        lbl.pack(side=side, padx=padx)
        return lbl

    def _on_refresh_board(self, cost):
        if self.data.modes["hard"].churu < cost:
            messagebox.showwarning(
                "아지트 츄르 부족", f"갱신에는 아지트 {format_number(cost)} 츄르가 필요합니다.")
            return
        if self.data.refresh_mission_board(is_free=False) == "refreshed":
            self.controller.update_ui_display()
            self.refresh()

    def _on_claim_mission(self, mission_uid):
        res = self.data.claim_squad_mission(mission_uid)
        if res.get("status") == "claimed":
            self.controller.update_ui_display()
            self.controller.check_and_notify_achievements()
            self.refresh()
            tags_str = "\n".join(
                f" · {t}" for t in res.get("synergy_tags", []))
            messagebox.showinfo(
                f"🎉 비밀 작전 완료! [{res['grade']}]",
                f"출격 소대: [{res['agent_names']}]\n작전명: {res['title']} (보상 배율 x{res['reward_mult']:.2f}배)\n\n"
                f"• 획득 보상: 아지트 {format_number(res['churu_reward'])} 츄르{res.get('bonus_msg', '')}\n\n"
                f"[적용된 소대 시너지]\n{tags_str or ' · 기본 작전 완료'}"
            )

    # ------------------------------------------
    # 4. [탭 2] 밀수 상자 더블 업 감정 & 핸들러
    # ------------------------------------------
    def _render_crate_tab(self):
        info_box = tk.LabelFrame(self._body, text="📜 밀수 상자 더블 업 감정 규칙", font=(
            "Malgun Gothic", 9, "bold"), bg="#252B3B", fg="#90CDF4", padx=8, pady=6)
        info_box.pack(fill=tk.X, pady=(0, 8))
        tk.Label(info_box, text="• [2배 감정 도전] 성공 시 보상 2배 + 유물 발견 확률 +15%p 상승!\n• 감정 실패 시 상자가 파손되어 누적 보상의 20%만 회수합니다.\n• 언제든 [안전 정산]으로 확정 보상 수령 및 유물 판정이 가능합니다.",
                 font=("Malgun Gothic", 8), bg="#252B3B", fg="#E2E8F0", justify=tk.LEFT, anchor="w").pack(fill=tk.X)

        crate_box = tk.LabelFrame(self._body, text="📦 미스터리 밀수 상자 감정소", font=(
            "Malgun Gothic", 9, "bold"), bg="#252B3B", fg="#FFD700", padx=8, pady=8)
        crate_box.pack(fill=tk.BOTH, expand=True)

        sess = self.data.appraisal_session
        if sess:
            step = sess["step"]
            step_bar = "  ".join(
                f"[{'★' if i < step else str(i + 1)}단계]" for i in range(4))
            tk.Label(crate_box, text=f"{CRATE_TIERS[sess['tier']]['name']}\n{step_bar}", font=(
                "Malgun Gothic", 10, "bold"), bg="#1E222D", fg="#FFD700", relief=tk.GROOVE, bd=1, pady=8).pack(fill=tk.X, pady=(2, 6))
            tk.Label(crate_box, text=f"💰 현재 확보 보상: 아지트 {format_number(sess['current_churu'])} 츄르\n🏺 정산 시 비밀 유물 발견 확률: {int(round(sess['relic_chance'] * 100))}%", font=(
                "Malgun Gothic", 9, "bold"), bg="#1E222D", fg="#68D391", relief=tk.GROOVE, bd=1, pady=10).pack(fill=tk.X, pady=(0, 10))
            if step < len(APPRAISAL_SUCCESS_RATES):
                tk.Button(crate_box, text=f"🔥 2배 감정 도전! (성공률 {int(round(APPRAISAL_SUCCESS_RATES[step] * 100))}%)", font=(
                    "Malgun Gothic", 9, "bold"), bg="#DD6B20", fg="#FFFFFF", height=2, cursor="hand2", command=self._on_push_appraisal).pack(fill=tk.X, pady=(0, 6))
            tk.Button(crate_box, text="💰 안전 정산 (보상 수령 & 유물 판정)", font=("Malgun Gothic", 9, "bold"), bg="#38A169",
                      fg="#FFFFFF", height=2, cursor="hand2", command=self._on_claim_appraisal).pack(fill=tk.X)
        else:
            for t_key, cfg in CRATE_TIERS.items():
                cnt = self.data.mystery_crates.get(t_key, 0)
                row = tk.Frame(crate_box, bg="#1E222D", bd=1,
                               relief=tk.GROOVE, padx=8, pady=7)
                row.pack(fill=tk.X, pady=4)
                tk.Label(row, text=f"{cfg['name']}  (보유: {cnt}개)\n기본: CPS {cfg['mins']}분치 · 유물 확률 {int(round(cfg['base_relic'] * 100))}%", font=(
                    "Malgun Gothic", 8, "bold"), bg="#1E222D", fg=cfg["color"] if cnt > 0 else "#718096", justify=tk.LEFT, anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)
                tk.Button(row, text="🔍 감정" if cnt > 0 else "없음", font=("Malgun Gothic", 8, "bold"), bg="#805AD5" if cnt > 0 else "#2D3748", fg="#FFFFFF" if cnt > 0 else "#718096",
                          width=9, height=2, state=tk.NORMAL if cnt > 0 else tk.DISABLED, cursor="hand2", command=lambda k=t_key: self._on_open_crate(k)).pack(side=tk.RIGHT)

    def _on_open_crate(self, tier):
        if self.data.start_crate_appraisal(tier).get("status") == "started":
            self.refresh()

    def _on_push_appraisal(self):
        res = self.data.push_crate_appraisal()
        if res.get("status") == "failed":
            self.controller.update_ui_display()
            messagebox.showwarning(
                "💥 감정 실패 (밀수품 파손)", f"과도한 감정 시도로 밀수품이 파손되었다냥!\n파편 회수 보상: 아지트 {format_number(res['salvage'])} 츄르")
        elif res.get("status") == "claimed":
            self._show_appraisal_result(res)
        self.refresh()

    def _on_claim_appraisal(self):
        res = self.data.claim_crate_appraisal()
        if res.get("status") == "claimed":
            self._show_appraisal_result(res)
            self.refresh()

    def _show_appraisal_result(self, res):
        self.controller.update_ui_display()
        msg = f"• 최종 정산 보상: 아지트 {format_number(res['payout'])} 츄르"
        rel = res.get("relic")
        if rel:
            if rel["is_new"]:
                msg += f"\n\n🎉 [신규 비밀 유물 발견!] {rel['name']} (Lv.1)\n🌟 최초 발견 보너스: 공용 스킬 포인트 +1 SP 획득!"
            elif rel.get("failed"):
                msg += (f"\n\n💨 [유물 강화 실패] {rel['name']} (Lv.{rel['lv']} 유지)"
                        f"\n🪙 위로금: 아지트 {format_number(rel['consolation'])} 츄르")
            else:
                msg += f"\n\n⬆️ [유물 중복 강화!] {rel['name']} → Lv.{rel['lv']} 승급!"
        messagebox.showinfo("🏺 밀수품 감정 정산 완료", msg)

    # ------------------------------------------
    # 5. [탭 3] 비밀 유물 도감 렌더링
    # ------------------------------------------
    def _render_relic_tab(self):
        # 위 설명: 한 줄 더 늘려서 글자가 잘리지 않게
        tk.Label(
            self._body,
            text=(f"🏺 비밀 유물 도감 ({len(self.data.relics)} / {len(SECRET_RELICS)}종 발견)\n"
                  f"※ 최초 발견 시 +1 SP · 중복 획득 시 강화 (최대 Lv.5)\n"
                  "※ 강화 성공률: " + " · ".join(
                      f"Lv.{lv + 1} {int(round(self.data.get_relic_upgrade_rate(lv) * 100))}%" for lv in range(1, 5))),
            font=("Malgun Gothic", 8, "bold"), bg="#252B3B", fg="#FFD700",
            relief=tk.GROOVE, bd=1, pady=5, justify=tk.CENTER
        ).pack(fill=tk.X, pady=(0, 6))

        # 유물 카드 목록: 유물이 늘어나도 볼 수 있게 스크롤
        wrap = tk.Frame(self._body, bg="#1E222D")
        wrap.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(wrap, bg="#1E222D", highlightthickness=0)
        sb = tk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        grid_frame = tk.Frame(canvas, bg="#1E222D")
        grid_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=grid_frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        def _on_wheel(event):
            if canvas.winfo_exists() and canvas.yview() != (0.0, 1.0):
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_wheel(widget):
            widget.bind("<MouseWheel>", _on_wheel)
            for child in widget.winfo_children():
                _bind_wheel(child)

        for idx, (r_id, r_cfg) in enumerate(SECRET_RELICS.items()):
            lv = self.data.relics.get(r_id, 0)
            card = tk.Frame(grid_frame, bg="#282E3D" if lv >
                            0 else "#161922", bd=1, relief=tk.GROOVE, padx=6, pady=6)
            card.grid(row=idx // 2, column=idx %
                      2, padx=3, pady=3, sticky="nsew")

            if lv > 0:
                name_txt, desc_txt = f"{r_cfg['name']} [Lv.{lv}/5]", f"{r_cfg['desc']}\n▶ 적용: +{int(round(r_cfg['per_lv'] * lv * 100))}%"
                fg_name, fg_desc = ("#FFD700" if lv >=
                                    5 else "#63B3ED"), "#F0F4F8"
            else:
                name_txt, desc_txt = "🔒 ??? [Lv.0/5]", f"{r_cfg['desc']}\n▶ 밀수 상자 정산 시 발견"
                fg_name, fg_desc = "#718096", "#4A5568"

            # 왼쪽: 유물 도트 아이콘 (미발견이면 실루엣), 오른쪽: 이름·설명
            make_relic_icon_canvas(card, r_id, px=3, locked=(lv == 0), bg=card.cget(
                "bg")).pack(side=tk.LEFT, padx=(2, 6))
            text_box = tk.Frame(card, bg=card.cget("bg"))
            text_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            tk.Label(text_box, text=name_txt, font=("Malgun Gothic", 8, "bold"), bg=card.cget(
                "bg"), fg=fg_name, justify=tk.LEFT, anchor="w").pack(fill=tk.X, pady=(0, 2))
            tk.Label(text_box, text=desc_txt, font=("Malgun Gothic", 8), bg=card.cget(
                "bg"), fg=fg_desc, justify=tk.LEFT, anchor="w", wraplength=140).pack(fill=tk.X)

        for c in range(2):
            grid_frame.columnconfigure(c, weight=1, uniform="relic_col")
        _bind_wheel(canvas)
        _bind_wheel(grid_frame)

    # ------------------------------------------
    # 6. [탭 4] 현장 요원 편성 & 명예의 전당
    # ------------------------------------------
    def _render_roster_tab(self):
        deploy_box = tk.LabelFrame(self._body, text="🏢 아지트 현장 배치 (CPS 배율 버프 슬롯)", font=(
            "Malgun Gothic", 9, "bold"), bg="#252B3B", fg="#FFD700", padx=8, pady=5)
        deploy_box.pack(fill=tk.X, pady=(0, 6))

        for sk, s_title in [("cheese", "1번 슬롯 (치즈)"), ("samsek", "2번 슬롯 (삼색)"), ("black", "3번 슬롯 (올블랙)")]:
            row = tk.Frame(deploy_box, bg="#1E222D", bd=1,
                           relief=tk.GROOVE, padx=6, pady=4)
            row.pack(fill=tk.X, pady=2)
            ag = self.data.get_agent_by_id(self.data.deployed_slots.get(sk))
            if ag:
                spec = ag.get("specialty") or evaluate_agent_traits(
                    ag.get("style", {}))["specialty"]
                on_mission = self.data.get_agent_status(ag["id"])[0] == "mission"
                job_tag = " · 🚀파견 겸직 중" if on_mission else ""
                txt = f"{s_title}: [{ag['name']}] ({spec}) x{self.data._get_hard_slot_agent_mult(sk, 'hard'):.2f}{job_tag}"
            else:
                txt = f"{s_title}: (비어 있음 · 휴업)"
            tk.Label(row, text=txt, font=("Malgun Gothic", 8, "bold"), bg="#1E222D",
                     fg="#F0F4F8" if ag else "#A0AEC0", anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Button(row, text="교대", font=("Malgun Gothic", 8, "bold"), bg="#3182CE", fg="#FFFFFF", cursor="hand2",
                      command=lambda slot_k=sk: self._on_pick_agent_for_slot(slot_k)).pack(side=tk.RIGHT, padx=(3, 0))
            if ag:
                tk.Button(row, text="해제", font=("Malgun Gothic", 8), bg="#718096", fg="#FFFFFF", cursor="hand2",
                          command=lambda slot_k=sk: self._on_unassign_slot(slot_k)).pack(side=tk.RIGHT)

        tk.Label(self._body, text=f"🎖️ 졸업 요원 명예의 전당 (총 {len(self.data.graduates)}명)", font=(
            "Malgun Gothic", 9, "bold"), bg="#1E222D", fg="#63B3ED", anchor="w").pack(fill=tk.X, pady=(2, 3))

        list_wrap = tk.Frame(self._body, bg="#1E222D")
        list_wrap.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(list_wrap, bg="#1E222D", highlightthickness=0)
        sb = tk.Scrollbar(list_wrap, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg="#1E222D")

        inner.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(
            win_id, width=e.width))
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        def _on_wheel(event):
            if canvas.winfo_exists() and canvas.yview() != (0.0, 1.0):
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<MouseWheel>", _on_wheel)
        inner.bind("<MouseWheel>", _on_wheel)

        slot_short = {"cheese": "1번 슬롯", "samsek": "2번 슬롯", "black": "3번 슬롯"}
        for idx, ag in enumerate(self.data.graduates, start=1):
            st, extra = self.data.get_agent_status(ag["id"])
            tr = evaluate_agent_traits(ag.get("style", {}))
            home_slot = self.data.get_agent_slot(ag["id"])
            badge, badge_fg = (f"🏢 {slot_short.get(extra, '')}", "#68D391") if st == "deployed" else (
                (f"🚀 파견 중{' (' + slot_short.get(home_slot, '') + ' 겸직)' if home_slot else ''}", "#F6AD55")
                if st == "mission" else ("💤 대기 중", "#CBD5E0"))
            card = tk.Frame(inner, bg="#282E3D", bd=1,
                            relief=tk.GROOVE, padx=6, pady=4)
            card.pack(fill=tk.X, pady=2)
            card.bind("<MouseWheel>", _on_wheel)
            lbl_l = tk.Label(card, text=f"#{idx} {ag['name']} | {tr['specialty']} | [{tr['pat_env']}] -{int(round((tr['pat_cut'] + tr['hat_cut']) * 100))}%", font=(
                "Malgun Gothic", 8, "bold"), bg="#282E3D", fg="#F0F4F8", anchor="w")
            lbl_l.pack(side=tk.LEFT)
            lbl_l.bind("<MouseWheel>", _on_wheel)
            lbl_r = tk.Label(card, text=badge, font=(
                "Malgun Gothic", 8, "bold"), bg="#282E3D", fg=badge_fg)
            lbl_r.pack(side=tk.RIGHT)
            lbl_r.bind("<MouseWheel>", _on_wheel)

    def _on_pick_agent_for_slot(self, slot_key):
        candidates = [ag for ag in self.data.graduates if self.data.get_agent_status(
            ag["id"])[0] != "mission"]
        if not candidates:
            messagebox.showinfo("교대 불가", "파견 중이 아닌 배치 가능 요원이 없습니다.")
            return
        # 대표 교대와 같은 얼굴 카드 화면에서 클릭으로 배치
        self.controller.show_agent_picker(slot_key)

    def _on_unassign_slot(self, slot_key):
        self.data.assign_agent_to_slot(slot_key, None)
        self.controller.update_ui_display()
        self.refresh()

# ==============================================================================
# [SCREEN 5] 츄르 자물쇠 & 중앙은행 금고 해킹 (VaultScreen)
# ==============================================================================


class VaultScreen(tk.Frame):
    """자물쇠 & 금고 추리 미니게임 통합 스크린 (상단 탭 선택 지원)"""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FFF8DC")
        self.controller = controller
        self.data = controller.data
        self._selected_tab = "lock"
        self._tab_btns = {}
        self._support_vars = {}
        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self, bg="#FFF8DC")
        header.pack(fill=tk.X, padx=14, pady=(10, 4))

        tk.Label(
            header, text="🔐 츄르 간식함 & 비밀 금고",
            font=("Malgun Gothic", 12, "bold"), bg="#FFF8DC", fg="#8B4513"
        ).pack()

        tk.Label(
            header, text="비밀 쪽지 힌트와 다이얼 소리를 단서로 번호를 맞혀보세요!",
            font=("Malgun Gothic", 8), bg="#FFF8DC", fg="#6E4B2A"
        ).pack(pady=(2, 0))

        self._tab_frame = tk.Frame(self, bg="#FFF8DC")
        self._tab_frame.pack(fill=tk.X, padx=14, pady=(6, 4))

        tabs = [("lock", "🎁 츄르 간식함 자물쇠"), ("vault", "👑 중앙은행 금고 해킹")]
        for idx, (t_key, t_label) in enumerate(tabs):
            btn = tk.Button(
                self._tab_frame, text=t_label, font=(
                    "Malgun Gothic", 9, "bold"),
                pady=4, cursor="hand2", command=lambda k=t_key: self._switch_tab(k)
            )
            btn.grid(row=0, column=idx, padx=3, sticky="nsew")
            self._tab_btns[t_key] = btn
            self._tab_frame.columnconfigure(idx, weight=1)

        self._body = tk.Frame(self, bg="#FFF8DC")
        self._body.pack(fill=tk.BOTH, expand=True, padx=14, pady=4)

        bottom = tk.Frame(self, bg="#FFF8DC")
        bottom.pack(fill=tk.X, padx=14, pady=(4, 12))

        tk.Button(
            bottom, text="🔙 메인 화면으로 돌아가기", font=("Malgun Gothic", 10, "bold"),
            bg="#708090", fg="#FFFFFF", height=2, cursor="hand2",
            command=self.controller.show_main_screen
        ).pack(fill=tk.X)

    def _switch_tab(self, tab_key):
        if self._selected_tab != tab_key:
            self._selected_tab = tab_key
            self.refresh()

    def update_ui(self):
        pass

    def refresh(self):
        if self.data.vault_session is not None:
            self._selected_tab = "vault" if self.data.vault_session["tier"] in (
                "core", "core_sim") else "lock"

        self._tab_btns["lock"].grid(row=0, column=0, padx=3, sticky="nsew")
        self._tab_btns["vault"].grid(row=0, column=1, padx=3, sticky="nsew")
        self._tab_frame.columnconfigure(0, weight=1, uniform="v_tab")
        self._tab_frame.columnconfigure(1, weight=1, uniform="v_tab")

        for k, btn in self._tab_btns.items():
            if k == self._selected_tab:
                btn.config(bg="#FFB6C1", fg="#8B0000", relief=tk.SUNKEN)
            else:
                btn.config(bg="#FFE4C4", fg="#5C3317", relief=tk.GROOVE)

        for w in self._body.winfo_children():
            w.destroy()

        if self.data.vault_session is not None:
            self._render_active_ui()
        elif self._selected_tab == "lock":
            self._render_lock_lobby()
        else:
            self._render_vault_lobby()

    def _build_key_shop_header(self, key_type, subtitle_text, fg_color="#D2691E"):
        is_core = (key_type == "core")
        cur_cnt = self.data.core_keys if is_core else self.data.vault_keys
        item_label = "💳 보안 카드키" if is_core else "🔑 간식함 열쇠"

        hdr = tk.Frame(self._body, bg="#FFFDF0", bd=1,
                       relief=tk.GROOVE, padx=10, pady=6)
        hdr.pack(fill=tk.X, pady=(0, 6))

        top_row = tk.Frame(hdr, bg="#FFFDF0")
        top_row.pack(fill=tk.X)

        tk.Label(
            top_row, text=f"{item_label}: {cur_cnt} / 10개",
            font=("Malgun Gothic", 9, "bold"), bg="#FFFDF0", fg=fg_color
        ).pack(side=tk.LEFT)

        is_max = (cur_cnt >= 10)
        key_price = self.data.get_vault_key_price(key_type)
        can_buy = (not is_max) and (self.data.churu >= key_price)
        btn_txt = "보유 한도 MAX" if is_max else f"{item_label} 구매 ({format_number(key_price)})"

        tk.Button(
            top_row, text=btn_txt, font=("Malgun Gothic", 8, "bold"),
            bg="#FFA500" if can_buy else "#CCCCCC", fg="#FFFFFF",
            state=tk.NORMAL if can_buy else tk.DISABLED, cursor="hand2",
            command=lambda kt=key_type: self._on_buy_key(kt)
        ).pack(side=tk.RIGHT)

        tk.Label(
            hdr, text=subtitle_text, font=("Malgun Gothic", 8),
            bg="#FFFDF0", fg="#5C3317", justify=tk.LEFT, anchor="w",
            wraplength=390
        ).pack(fill=tk.X, pady=(3, 0))

    def _on_buy_key(self, key_type):
        res = self.data.buy_vault_key(key_type)
        if res == "success":
            self.controller.update_ui_display()
            self.refresh()
        elif res == "insufficient":
            messagebox.showwarning("츄르 부족", "구매할 츄르가 부족하다냥!")

    def _render_lock_lobby(self):
        self._build_key_shop_header(
            "vault",
            "• 4자리 간식함 전용 열쇠입니다. (출석 또는 상단 구매로 획득)\n• 2턴 이내에 열면 [직감 보너스]로 보상이 2배!",
            fg_color="#D2691E"
        )

        for t_key in ("sim", "standard"):
            cfg = VAULT_TIERS[t_key]
            card = tk.Frame(self._body, bg="#FFFFFF", bd=2,
                            relief=tk.GROOVE, padx=10, pady=8)
            card.pack(fill=tk.X, pady=5)
            top = tk.Frame(card, bg="#FFFFFF")
            top.pack(fill=tk.X)

            title = get_vault_tier_name(t_key, self.data.active_mode)
            cost_txt = "무료 (연습 모드)" if cfg["key_cost"] == 0 else f"열쇠 {cfg['key_cost']}개"

            tk.Label(top, text=f"{title}\n({cfg['digits']}자리 · {cfg['max_turns']}턴 | {cost_txt})", font=(
                "Malgun Gothic", 9, "bold"), bg="#FFFFFF", fg="#5C3317", justify=tk.LEFT, anchor="w").pack(side=tk.LEFT)

            can_enter = (self.data.vault_keys >= cfg["key_cost"])
            tk.Button(top, text="🔓 도전하기" if can_enter else "열쇠 부족", font=("Malgun Gothic", 8, "bold"), bg="#32CD32" if can_enter else "#CCCCCC", fg="#FFFFFF",
                      width=10, height=2, state=tk.NORMAL if can_enter else tk.DISABLED, cursor="hand2", command=lambda k=t_key: self._on_start(k, [])).pack(side=tk.RIGHT)

            churu_str = format_number(self.data.get_vault_clear_reward(t_key))
            is_hard = self.data.active_mode == "hard"
            odds = format_vault_crate_odds(t_key) if is_hard else ""
            g_odds = format_vault_crate_odds(t_key, True) if is_hard else ""
            tk.Label(card, text=f"• 기본 보상: {churu_str} 츄르  |  ⚡ 2턴 이내 성공: 츄르 보상 2배", font=(
                "Malgun Gothic", 8), bg="#FFFFFF", fg="#444444", anchor="w").pack(fill=tk.X, pady=(4, 0))
            if odds or g_odds:
                tk.Label(card, text=f"• 📦 상자 확률: {odds or '없음'}  |  ⚡ {g_odds}", font=(
                    "Malgun Gothic", 8), bg="#FFFFFF", fg="#8B4513", anchor="w").pack(fill=tk.X)

    def _render_vault_lobby(self):
        has_hard = (len(self.data.graduates) > 0)
        sub_txt = (
            "• 5자리 코어 금고 전용 보안 카드키입니다.\n• 실전 침투 시 요원 서포터 최대 2명 / 2 EP 지원"
            if has_hard else
            "• 5자리 코어 금고 모의 해킹 전용 보안 카드키입니다."
        )
        self._build_key_shop_header("core", sub_txt, fg_color="#8B008B")

        if has_hard and self.data.graduates:
            sup_box = tk.LabelFrame(
                self._body, text="🕵️ 해킹 서포터 선택 (실전 코어 금고 전용 · 최대 2명)",
                font=("Malgun Gothic", 8, "bold"), bg="#FFF8DC", fg="#5C3317", padx=6, pady=3
            )
            sup_box.pack(fill=tk.X, pady=(0, 5))

            for ag in self.data.graduates[:5]:
                aid = ag["id"]
                var = self._support_vars.setdefault(
                    aid, tk.BooleanVar(value=False))
                tr = evaluate_agent_traits(ag.get("style", {}))
                sk = AGENT_HACK_SKILLS.get(tr["specialty"], {})

                def _chk(v=var):
                    if sum(1 for bv in self._support_vars.values() if bv.get()) > 2:
                        v.set(False)
                        messagebox.showwarning(
                            "인원 초과", "서포터는 최대 2명까지만 선택할 수 있습니다!")

                tk.Checkbutton(
                    sup_box, text=f"{ag['name']} [{tr['specialty']}] → {sk.get('name')} ({sk.get('cost')}EP)",
                    variable=var, font=("Malgun Gothic", 8), bg="#FFFFFF", fg="#333333",
                    anchor="w", padx=6, pady=1, cursor="hand2", command=_chk
                ).pack(fill=tk.X, pady=1)

        tiers_to_show = ("core_sim", "core") if has_hard else ("core_sim",)
        for t_key in tiers_to_show:
            cfg = VAULT_TIERS[t_key]
            is_sim = (t_key == "core_sim")
            card = tk.Frame(self._body, bg="#FFFFFF", bd=2,
                            relief=tk.GROOVE, padx=10, pady=6)
            card.pack(fill=tk.X, pady=3)
            top = tk.Frame(card, bg="#FFFFFF")
            top.pack(fill=tk.X)

            cost_txt = f"카드키 {cfg['key_cost']}장 · 스킬 불가" if is_sim else f"카드키 {cfg['key_cost']}장 · 스킬 가능"
            churu_str = format_number(self.data.get_vault_clear_reward(t_key))
            reward_line = (
                f"• 기본 보상: {churu_str} 츄르 | ⚡ 2턴 이내: 2배"
                if is_sim else
                f"• 기본 보상: {churu_str} 츄르 | ⚡ 2턴 이내: 2배\n"
                f"• 📦 상자 확률: {format_vault_crate_odds(t_key)} | ⚡ {format_vault_crate_odds(t_key, True)}"
            )

            tk.Label(
                top, text=f"{get_vault_tier_name(t_key, self.data.active_mode)}\n({cfg['digits']}자리 · {cfg['max_turns']}턴 | {cost_txt})",
                font=("Malgun Gothic", 9, "bold"), bg="#FFFFFF",
                fg="#2B6CB0" if is_sim else "#8B0000", justify=tk.LEFT, anchor="w"
            ).pack(side=tk.LEFT)

            can_enter = (self.data.core_keys >= cfg["key_cost"])
            sup_ids = [] if is_sim else [a for a, b in self._support_vars.items() if b.get()]
            tk.Button(
                top, text=(
                    "🔓 연습 시작" if is_sim else "🔓 금고 침투") if can_enter else "카드키 부족",
                font=("Malgun Gothic", 8, "bold"),
                bg=("#3182CE" if is_sim else "#8A2BE2") if can_enter else "#CCCCCC",
                fg="#FFFFFF", width=11, height=2,
                state=tk.NORMAL if can_enter else tk.DISABLED, cursor="hand2",
                command=lambda k=t_key, s=sup_ids: self._on_start(k, s)
            ).pack(side=tk.RIGHT)

            tk.Label(
                card, text=reward_line, font=("Malgun Gothic", 8),
                bg="#FFFFFF", fg="#444444", anchor="w", justify=tk.LEFT, wraplength=390
            ).pack(fill=tk.X, pady=(3, 0))

    def _render_active_ui(self):
        sess = self.data.vault_session
        n = sess["digits"]
        rem_turns = sess["max_turns"] - sess["turn"]
        title = get_vault_tier_name(
            sess["tier"], sess.get("mode", self.data.active_mode))
        ep_txt = f"  |  ⚡ EP: {sess['ep']}" if sess.get("support_ids") else ""

        top_bar = tk.Frame(self._body, bg="#FFFDF0", bd=1,
                           relief=tk.GROOVE, padx=8, pady=5)
        top_bar.pack(fill=tk.X, pady=(0, 4))
        tk.Label(top_bar, text=f"{title}  |  남은 기회: {rem_turns}/{sess['max_turns']}턴{ep_txt}", font=(
            "Malgun Gothic", 9, "bold"), bg="#FFFDF0", fg="#8B4513").pack()

        revealed = sess.get("revealed_pos", [])
        slot_view = "  ".join(
            f"[{sess['secret'][i]}]" if i in revealed else "[ ? ]" for i in range(n))
        tk.Label(top_bar, text=f"다이얼 ({n}자리 중복 없음):  {slot_view}", font=(
            "Malgun Gothic", 9, "bold"), bg="#FFFDF0", fg="#2E8B57").pack(pady=(2, 0))

        clue_box = tk.LabelFrame(self._body, text="📜 확보된 비밀 쪽지", font=(
            "Malgun Gothic", 8, "bold"), bg="#FFFFFF", fg="#8B4513", padx=8, pady=4)
        clue_box.pack(fill=tk.X, pady=(0, 4))
        logs = sess["all_clues"][:sess["unlocked_clues"]] + \
            sess.get("skill_logs", [])
        tk.Label(clue_box, text="\n".join(logs), font=("Malgun Gothic", 8), bg="#FFFFFF",
                 fg="#333333", anchor="w", justify=tk.LEFT, wraplength=385).pack(fill=tk.X)

        hist_box = tk.LabelFrame(self._body, text="🔔 다이얼 시도 기록 (찰칵: 정위치 / 달그락: 자리다름)", font=(
            "Malgun Gothic", 8, "bold"), bg="#FFFDF0", fg="#D2691E", padx=6, pady=3)
        hist_box.pack(fill=tk.BOTH, expand=True, pady=(0, 4))

        if not sess["history"]:
            tk.Label(hist_box, text="아직 다이얼을 돌리지 않았습니다. 숫자를 입력해 보세요!", font=(
                "Malgun Gothic", 8), bg="#FFFDF0", fg="#888888").pack(pady=5)
        else:
            for h in sess["history"]:
                code_str = " ".join(map(str, h["digits"]))
                tk.Label(hist_box, text=f"#{h['turn']}턴  [{code_str}]  →  찰칵: {h['sync']}  |  달그락: {h['exist']}", font=(
                    "Malgun Gothic", 8, "bold"), bg="#FFFFFF", fg="#333333", anchor="w", padx=8, pady=2, relief=tk.GROOVE, bd=1).pack(fill=tk.X, pady=1)

        if sess.get("support_ids") and VAULT_TIERS.get(sess["tier"], {}).get("allow_skill", False):
            sk_row = tk.Frame(self._body, bg="#FFF8DC")
            sk_row.pack(fill=tk.X, pady=(0, 4))
            for aid in sess["support_ids"]:
                ag = self.data.get_agent_by_id(aid)
                if not ag:
                    continue
                tr = evaluate_agent_traits(ag.get("style", {}))
                sk = AGENT_HACK_SKILLS.get(tr["specialty"], {})
                can_use = (sess["ep"] >= sk.get("cost", 99))
                tk.Button(sk_row, text=f"{tr['specialty'][:2]} {sk.get('name')} ({sk.get('cost')}EP)", font=("Malgun Gothic", 8, "bold"), bg="#4682B4" if can_use else "#CCCCCC",
                          fg="#FFFFFF", state=tk.NORMAL if can_use else tk.DISABLED, cursor="hand2", command=lambda a=aid: self._on_use_skill(a)).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        memo_row = tk.Frame(self._body, bg="#FFF8DC")
        memo_row.pack(fill=tk.X, pady=(0, 4))
        elim, marks = set(sess.get("eliminated_nums", [])
                          ), sess.setdefault("memo_marks", {})

        for d in range(10):
            ds = str(d)
            if d in elim:
                bg_c, fg_c, txt = "#FFB6C1", "#8B0000", f"×{d}"
            elif marks.get(ds) == "no":
                bg_c, fg_c, txt = "#D3D3D3", "#777777", f"×{d}"
            elif marks.get(ds) == "yes":
                bg_c, fg_c, txt = "#90EE90", "#006400", f"○{d}"
            else:
                bg_c, fg_c, txt = "#FFFFFF", "#5C3317", str(d)
            tk.Button(memo_row, text=txt, font=("Malgun Gothic", 8, "bold"), bg=bg_c, fg=fg_c, width=3, cursor="hand2",
                      command=lambda k=ds, is_e=(d in elim): self._toggle_memo(k, is_e)).pack(side=tk.LEFT, expand=True, padx=1)

        in_row = tk.Frame(self._body, bg="#FFF8DC")
        in_row.pack(fill=tk.X, pady=(0, 2))
        self._entry_var = tk.StringVar()
        ent = tk.Entry(in_row, textvariable=self._entry_var, font=(
            "Malgun Gothic", 11, "bold"), justify=tk.CENTER, width=12)
        ent.pack(side=tk.LEFT, padx=(0, 6))
        ent.focus_set()
        ent.bind("<Return>", lambda e: self._on_submit())

        tk.Button(in_row, text=f"🔓 번호 맞추기 ({n}자리)", font=("Malgun Gothic", 9, "bold"), bg="#32CD32", fg="#FFFFFF",
                  cursor="hand2", command=self._on_submit).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        tk.Button(in_row, text="포기", font=("Malgun Gothic", 8, "bold"), bg="#DC143C",
                  fg="#FFFFFF", width=5, cursor="hand2", command=self._on_abort).pack(side=tk.RIGHT)

    def _toggle_memo(self, digit_str, is_eliminated):
        if is_eliminated or not self.data.vault_session:
            return
        marks = self.data.vault_session.setdefault("memo_marks", {})
        cur = marks.get(digit_str)
        marks[digit_str] = "no" if cur is None else (
            "yes" if cur == "no" else None)
        if marks[digit_str] is None:
            marks.pop(digit_str, None)
        self.refresh()

    def _on_start(self, tier, support_ids):
        if self.data.start_vault_session(tier, support_ids).get("status") == "started":
            self.controller.update_ui_display()
            self.refresh()

    def _on_use_skill(self, agent_id):
        status = self.data.use_vault_skill(agent_id).get("status")
        if status == "ok":
            self.refresh()
        elif status == "need_guess":
            messagebox.showinfo("스킬 대기", "먼저 최소 1회 번호를 시도한 뒤에 사용할 수 있습니다!")
        elif status == "no_sync_match":
            messagebox.showwarning("스캔 실패", "직전 입력에 찰칵(정위치)한 숫자가 없습니다!")
        elif status == "no_more_clues":
            messagebox.showinfo("해독 완료", "이미 모든 비밀 쪽지가 공개되었습니다!")
        elif status == "no_ep":
            messagebox.showinfo("EP 부족", "남은 EP가 부족해서 스킬을 쓸 수 없습니다!")
        elif status == "no_candidates":
            messagebox.showinfo("소거 완료", "더 지울 수 있는 오답 숫자가 없습니다!")
        else:
            self.refresh()  # 그 밖의 경우에도 버튼 상태를 최신으로

    def _on_submit(self):
        sess = self.data.vault_session
        if not sess:
            return
        raw = self._entry_var.get().strip()
        n = sess["digits"]
        if not raw.isdigit() or len(raw) != n or len(set(raw)) != n:
            messagebox.showwarning(
                "입력 오류", f"서로 중복되지 않는 {n}자리 숫자를 입력해 주세요! (예: {'1234' if n == 4 else '12345'})")
            return

        res = self.data.submit_vault_guess([int(ch) for ch in raw])
        st = res.get("status")
        if st == "cracked":
            self.controller.update_ui_display()
            title = "⚡ 직감 보너스! 해제 성공!!" if res["is_genius"] else "🔓 해제 성공!"
            cr_map = {"normal": "📦 일반 밀수 상자", "rare": "💼 희귀 밀수 상자", "legend": "👑 전설 밀수 상자"}
            cr_msg = f"\n• 전리품: {cr_map[res['crate']]} 1개" if res.get(
                "crate") else ""
            messagebox.showinfo(
                title, f"{res['turn']}턴 만에 번호를 정확히 맞혔다냥!\n\n• 획득 보상: {format_number(res['churu'])} 츄르{cr_msg}")
        elif st == "failed":
            messagebox.showerror(
                "🔒 잠금 실패", f"제한 턴을 모두 소모했습니다...\n정답 번호는 [{res['answer']}] 였습니다!")
        self.refresh()

    def _on_abort(self):
        if messagebox.askyesno("도전 포기", "진행 중인 도전을 포기할까요? (사용한 열쇠는 반환되지 않습니다)"):
            self.data.vault_session = None
            self.data.save_game()
            self.refresh()

# ==============================================================================
# [SCREEN 6] 비밀 아지트 대표 요원 선택 (LeaderSelectScreen)
# ==============================================================================


class LeaderSelectScreen(tk.Frame):
    """졸업 요원들의 얼굴과 스펙을 보고 클릭해 아지트 대표로 지정하는 스크린"""

    SLOT_TITLES = {"cheese": "1번 슬롯 (치즈)", "samsek": "2번 슬롯 (삼색)", "black": "3번 슬롯 (올블랙)"}

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#1E222D")
        self.controller = controller
        self.data = controller.data
        self._slot_key = None  # None이면 대표 선택, 슬롯 키면 현장 배치 선택
        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self, bg="#1E222D")
        header.pack(fill=tk.X, padx=14, pady=(12, 6))

        self._lbl_title = tk.Label(
            header, text="🎖️ 비밀 아지트 대표 요원 선택",
            font=("Malgun Gothic", 12, "bold"), bg="#1E222D", fg="#FFD700"
        )
        self._lbl_title.pack()
        self._lbl_sub = tk.Label(
            header, text="아지트 메인에 세울 요원을 클릭하세요",
            font=("Malgun Gothic", 8), bg="#1E222D", fg="#A0AEC0"
        )
        self._lbl_sub.pack(pady=(2, 0))

        wrap = tk.Frame(self, bg="#1E222D")
        wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=4)

        self._canvas = tk.Canvas(wrap, bg="#1E222D", highlightthickness=0)
        sb = tk.Scrollbar(wrap, orient="vertical", command=self._canvas.yview)
        self._grid_frame = tk.Frame(self._canvas, bg="#1E222D")

        self._grid_frame.bind(
            "<Configure>",
            lambda e: self._canvas.configure(
                scrollregion=self._canvas.bbox("all"))
        )
        win_id = self._canvas.create_window(
            (0, 0), window=self._grid_frame, anchor="nw")
        self._canvas.bind(
            "<Configure>", lambda e: self._canvas.itemconfig(win_id, width=e.width))
        self._canvas.configure(yscrollcommand=sb.set)

        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self._canvas.bind("<MouseWheel>", self._on_wheel)
        self._grid_frame.bind("<MouseWheel>", self._on_wheel)

        bottom = tk.Frame(self, bg="#1E222D")
        bottom.pack(fill=tk.X, padx=14, pady=(6, 12))
        self._btn_back = tk.Button(
            bottom, text="🔙 아지트 메인으로 돌아가기", font=("Malgun Gothic", 10, "bold"),
            bg="#4A5568", fg="#FFFFFF", height=2, cursor="hand2",
            command=self._go_back
        )
        self._btn_back.pack(fill=tk.X)

    def open_for_leader(self):
        self._slot_key = None
        self.refresh()

    def open_for_slot(self, slot_key):
        self._slot_key = slot_key
        self.refresh()

    def _go_back(self):
        if self._slot_key:
            self.controller.show_mission_screen()
        else:
            self.controller.show_main_screen()

    @staticmethod
    def _center_mini_cat(mini, w, h, max_scale=0.65):
        """미니 캔버스에 그린 고양이를 실제 그림 범위 기준으로 정가운데에 맞추고 칸에 맞게 축소"""
        bb = mini.bbox("all")
        if not bb:
            return
        bw, bh = max(1, bb[2] - bb[0]), max(1, bb[3] - bb[1])
        scale = min(max_scale, (w - 8) / bw, (h - 8) / bh)
        mini.move("all", w / 2 - (bb[0] + bb[2]) / 2, h / 2 - (bb[1] + bb[3]) / 2)
        mini.scale("all", w / 2, h / 2, scale, scale)

    def _on_wheel(self, event):
        if self.winfo_ismapped() and self._canvas.winfo_exists() and self._canvas.yview() != (0.0, 1.0):
            self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def update_ui(self):
        pass

    def refresh(self):
        for w in self._grid_frame.winfo_children():
            w.destroy()

        slot_mode = self._slot_key is not None
        if slot_mode:
            self._lbl_title.config(text=f"🏢 {self.SLOT_TITLES.get(self._slot_key, '')} 요원 배치")
            self._lbl_sub.config(text="이 슬롯에 배치할 요원을 클릭하세요 (파견 중인 요원은 제외)")
            self._btn_back.config(text="🔙 작전 화면으로 돌아가기")
            cur_id = self.data.deployed_slots.get(self._slot_key)
            agents = [ag for ag in self.data.graduates
                      if self.data.get_agent_status(ag["id"])[0] != "mission"]
        else:
            self._lbl_title.config(text="🎖️ 비밀 아지트 대표 요원 선택")
            self._lbl_sub.config(text="아지트 메인에 세울 요원을 클릭하세요")
            self._btn_back.config(text="🔙 아지트 메인으로 돌아가기")
            cur_leader = self.data.get_hard_leader()
            cur_id = cur_leader["id"] if cur_leader else None
            agents = list(self.data.graduates)

        for idx, ag in enumerate(agents):
            is_cur = (ag["id"] == cur_id)
            card_bg = "#2C354D" if is_cur else "#252B3B"
            card = tk.Frame(
                self._grid_frame, bg=card_bg,
                highlightbackground="#FFD700" if is_cur else "#4A5568",
                highlightthickness=2 if is_cur else 1,
                padx=6, pady=6, cursor="hand2"
            )
            card.grid(row=idx // 2, column=idx %
                      2, padx=4, pady=4, sticky="nsew")

            mini = CatCanvas(card, width=155, height=110, bg="#141824")
            try:
                mini.customize(**ag.get("style", {}))
            except ValueError:
                pass
            self._center_mini_cat(mini, 155, 110)
            mini.pack(pady=(0, 4))

            tr = evaluate_agent_traits(ag.get("style", {}))
            cut_pct = int(round((tr["pat_cut"] + tr["hat_cut"]) * 100))
            restyle_cnt = int(ag.get("restyle_count", 0))
            cost_txt = "외형변경 1회 무료" if restyle_cnt == 0 else f"외형변경 {restyle_cnt}회 완료"
            if slot_mode:
                other = self.data.get_agent_slot(ag["id"])
                cost_txt = (f"현재 {self.SLOT_TITLES.get(other, '').split(' ')[0]} 배치 중"
                            if other and other != self._slot_key else ("이 슬롯 배치 중" if is_cur else "대기 중"))

            lbl_name = tk.Label(
                card, text=f"{'★ ' if is_cur else ''}{ag['name']}",
                font=("Malgun Gothic", 9, "bold"), bg=card_bg,
                fg="#FFD700" if is_cur else "#F0F4F8"
            )
            lbl_name.pack()

            lbl_spec = tk.Label(
                card, text=f"{tr['specialty']} · 단축 -{cut_pct}%\n({cost_txt})",
                font=("Malgun Gothic", 8), bg=card_bg, fg="#CBD5E0", justify=tk.CENTER
            )
            lbl_spec.pack(pady=(1, 4))

            if slot_mode:
                cur_txt, pick_txt = "✔ 현재 배치 중", "👉 이 슬롯에 배치"
            else:
                cur_txt, pick_txt = "✔ 현재 아지트 대표", "👉 대표 요원 지정"
            btn = tk.Button(
                card,
                text=cur_txt if is_cur else pick_txt,
                font=("Malgun Gothic", 8, "bold"),
                bg="#38A169" if is_cur else "#805AD5",
                fg="#FFFFFF", state=tk.DISABLED if is_cur else tk.NORMAL,
                cursor="arrow" if is_cur else "hand2",
                command=lambda aid=ag["id"]: self._pick_leader(aid)
            )
            btn.pack(fill=tk.X)

            for widget in (card, mini, lbl_name, lbl_spec):
                widget.bind("<MouseWheel>", self._on_wheel)
                if not is_cur:
                    widget.bind("<Button-1>", lambda e,
                                aid=ag["id"]: self._pick_leader(aid))

        for c in range(2):
            self._grid_frame.columnconfigure(c, weight=1, uniform="ldr_col")

    def _pick_leader(self, agent_id):
        if self._slot_key:
            self.data.assign_agent_to_slot(self._slot_key, agent_id)
            self.controller.update_ui_display()
            self.controller.show_mission_screen()
            return
        if self.data.set_hard_leader(agent_id):
            try:
                self.controller.main_screen.cat_canvas.customize(
                    **self.data.cat_style)
            except ValueError:
                pass
            self.controller.show_main_screen()
