# screens/main_screen.py
import tkinter as tk
from cat_canvas import CatCanvas
from game_data import format_number
from screens.popups import CustomizePopup, AchievementPopup
from screens.ui_helpers import ChuruHoverLabel
from config import MAX_CHURU


class MainGameScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.bg_color)
        self.controller = controller
        self.data = controller.data

        self.shop_buttons = {}
        self._custom_win = None
        self._ach_win = None

        self.create_widgets()

    def create_widgets(self):
        # 상단 정보창 (츄르 개수)
        self.label_churu = ChuruHoverLabel(
            self,
            data=self.data,
            normal_fmt="🐾 츄르: {} 개",
            hover_fmt="{} 개",
            font=("Malgun Gothic", 20, "bold"),
            bg=self.controller.bg_color,
            fg="#D2691E",
        )
        self.label_churu.pack(pady=3)

        # 초당 자동 생산량(CPS) 표시
        self.label_cps = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 11),
            bg=self.controller.bg_color,
            fg="#8B4513",
        )
        self.label_cps.pack()

        # [환생 시스템] 현재 환생 정보 표시 레이블
        self.label_rebirth_info = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 10, "bold"),
            bg=self.controller.bg_color,
            fg="#9400D3",
        )
        self.label_rebirth_info.pack(pady=1)

        name_frame = tk.Frame(self, bg=self.controller.bg_color)
        name_frame.pack(pady=(2, 0))

        self.label_cat_name = tk.Label(
            name_frame,
            text="",
            font=("Malgun Gothic", 11, "bold"),
            bg=self.controller.bg_color,
            fg="#5C3317",
        )
        self.label_cat_name.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_rename = tk.Button(
            name_frame,
            text="✏️이름 변경",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFE4C4",
            fg="#8B4513",
            relief=tk.GROOVE,
            cursor="hand2",
            command=self.controller.handle_rename_cat,
        )
        self.btn_rename.pack(side=tk.LEFT)

        self.btn_customize = tk.Button(
            name_frame,
            text="🎨 꾸미기 상점",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFDAB9",
            fg="#8B4513",
            relief=tk.GROOVE,
            cursor="hand2",
            command=self.open_customize_popup,
        )
        self.btn_customize.pack(side=tk.LEFT, padx=(4, 0))

        self.btn_achievements = tk.Button(
            name_frame,
            text="🏆 업적",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFFACD",
            fg="#B8860B",
            relief=tk.GROOVE,
            cursor="hand2",
            command=self.open_achievement_popup,
        )
        self.btn_achievements.pack(side=tk.LEFT, padx=(3, 0))

        # 고양이 캔버스
        self.cat_canvas = CatCanvas(self, width=300, height=210)
        self.cat_canvas.pack(pady=3)
        self.cat_canvas.config(cursor="hand2")
        self.cat_canvas.bind("<Button-1>", self.controller.handle_cat_click)

        # 팁 안내 문구
        self.label_tip = tk.Label(
            self,
            text="🚨 사람 지나갈 때 [Spacebar]를 누르세요!",
            font=("Malgun Gothic", 9, "bold"),
            bg=self.controller.bg_color,
            fg="#FF0000",
        )
        self.label_tip.pack(pady=1)

        # ------------------------------------------------------------------
        # 🐾 고양이 친구 영입 전용 상점 구역
        # ------------------------------------------------------------------
        shop_outer_frame = tk.LabelFrame(
            self,
            text="🛒 고양이 영입 상점 🛒",
            font=("Malgun Gothic", 10, "bold"),
            bg=self.controller.bg_color,
            fg="#8B4513",
            padx=15,
            pady=5
        )
        shop_outer_frame.pack(fill=tk.X, padx=25, pady=3)

        for key in self.data.cats.keys():
            btn = tk.Button(
                shop_outer_frame,
                text="",
                font=("Malgun Gothic", 9),
                height=2,
                bg="#FFFFFF",
                bd=2,
                relief=tk.GROOVE,
                command=lambda k=key: self.controller.handle_buy(k),
            )
            btn.pack(fill=tk.X, pady=2)
            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_buy_ten(k))
            self.shop_buttons[key] = btn

        # ------------------------------------------------------------------
        # 하단 시스템 컨트롤 구역
        # ------------------------------------------------------------------
        ctrl_frame = tk.Frame(self, bg=self.controller.bg_color)
        ctrl_frame.pack(fill=tk.X, padx=25, pady=3)

        self.btn_rebirth = tk.Button(
            ctrl_frame,
            text="🔮 고양이 천국으로 환생하기",
            font=("Malgun Gothic", 10, "bold"),
            bg="#8A2BE2",
            fg="#FFFFFF",
            activebackground="#4B0082",
            height=1,
            command=self.controller.handle_rebirth,
        )
        self.btn_rebirth.pack(fill=tk.X, pady=1)

        sub_ctrl_frame = tk.Frame(ctrl_frame, bg=self.controller.bg_color)
        sub_ctrl_frame.pack(fill=tk.X, pady=1)

        self.btn_go_upgrade = tk.Button(
            sub_ctrl_frame,
            text="🏪 업그레이드",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFA500",
            fg="#FFFFFF",
            activebackground="#FF8C00",
            height=1,
            command=self.controller.show_upgrade_screen,
        )
        self.btn_go_upgrade.pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

        self.btn_go_gacha = tk.Button(
            sub_ctrl_frame,
            text="🎰 츄르 가챠",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FF1493",
            fg="#FFFFFF",
            activebackground="#C71585",
            height=1,
            command=self.controller.show_gacha_screen,
        )
        self.btn_go_gacha.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

        self.btn_reset = tk.Button(
            sub_ctrl_frame,
            text="초기화",
            font=("Malgun Gothic", 9),
            bg="#FFB6C1",
            fg="#FF0000",
            activebackground="#FF69B4",
            height=1,
            command=self.controller.handle_reset,
        )
        self.btn_reset.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

    # ─────────────────────────────────────────
    #  팝업 제어 및 갱신 위임
    # ─────────────────────────────────────────
    def open_customize_popup(self):
        if self.data.is_stealth:
            return
        if self._custom_win and self._custom_win.winfo_exists():
            self._custom_win.lift()
            return
        self._custom_win = CustomizePopup(self, self.controller)

    def refresh_customize_popup(self):
        if self._custom_win and self._custom_win.winfo_exists():
            self._custom_win.refresh()

    def open_achievement_popup(self):
        if self.data.is_stealth:
            return
        if self._ach_win and self._ach_win.winfo_exists():
            self._ach_win.lift()
            return
        self._ach_win = AchievementPopup(self, self.controller)

    def refresh_achievement_popup(self):
        if self._ach_win and self._ach_win.winfo_exists():
            self._ach_win.refresh()

    def close_all_popups(self):
        for win in (self._custom_win, self._ach_win):
            if win and win.winfo_exists():
                win.destroy()

    # ─────────────────────────────────────────
    #  메인 화면 UI 업데이트
    # ─────────────────────────────────────────
    def update_ui(self):
        self.label_cat_name.config(text=f"🏷 {self.data.cat_name}")
        self.label_churu.refresh()
        if self.data.churu >= MAX_CHURU:
            self.label_churu.config(text="🐾 츄르: 1000T 개 (MAX)")
        self.label_cps.config(
            text=f"⚡ 최종 생산: {format_number(self.data.cps)}/초 | 👆 클릭당: +{format_number(self.data.click_power)}"
        )

        # 환생 단계 및 저주 상태 표시
        bonus_percentage = int(self.data.total_rebirth_bonus * 100)
        if self.data.is_cursed:
            eff_tier = self.data.get_effective_rebirth_tier()
            self.label_rebirth_info.config(
                text=f"⚠️ 저주 적용: {eff_tier}단계 효과 (원래 {self.data.rebirth_tier}단계 | 보너스: +{bonus_percentage}%)",
                fg="#DC143C"
            )
        else:
            self.label_rebirth_info.config(
                text=f"현재 환생: {self.data.rebirth_tier}단계 (영구 생산력 보너스: +{bonus_percentage}%)",
                fg="#9400D3"
            )

        # 환생 버튼 상태 제어
        can_rebirth, milestone = self.data.check_next_rebirth_milestone()
        if can_rebirth == "cursed":
            bail_str = format_number(self.data.get_bail_cost())
            self.btn_rebirth.config(
                text=f"⚠️ 저주 상태! 가챠 화면에서 보석금({bail_str}) 납부 필요",
                state=tk.DISABLED, bg="#DC143C"
            )
        elif can_rebirth == "max_tier":
            self.btn_rebirth.config(
                text="🔮 최고 단계 환생 완료 (전설의 집사)",
                state=tk.DISABLED, bg="#555555"
            )
        elif can_rebirth:
            self.btn_rebirth.config(
                text=f"🔮 환생 가능! ({format_number(milestone['req_churu'])} 츄르 달성)",
                state=tk.NORMAL, bg="#8A2BE2"
            )
        else:
            self.btn_rebirth.config(
                text=f"🔒 환생 잠김 ({format_number(milestone['req_churu'])} 츄르 필요)",
                state=tk.DISABLED, bg="#A9A9A9"
            )

        # 보너스가 반영된 최종 생산 배율 계산
        rebirth_mult = 1.0 + self.data.total_rebirth_bonus
        _, style_bonus = self.data.get_style_collection_bonus()
        ach_prod_bonus = self.data.get_achievement_stat_bonuses()["prod"]
        catnip_mult = 1.0 + (self.data.get_catnip_bonus_pct() / 100.0)
        total_cps_mult = catnip_mult * rebirth_mult * \
            (1.0 + style_bonus + ach_prod_bonus)

        # 고양이 영입 버튼 갱신
        for key, cat in self.data.cats.items():
            if key in self.shop_buttons:
                cost_1 = format_number(cat["cost"])
                cost_10 = format_number(cat.get("cost_ten", cat["cost"]))
                mult, next_target = self.data.get_cat_milestone_info(
                    cat["count"])

                # 1마리당 최종 생산량 계산
                real_cps_per_cat = int(cat["cps"] * mult * total_cps_mult)

                if next_target:
                    if mult > 1:
                        milestone_tag = f"🔥x{mult} | 🎯{next_target}마리"
                    else:
                        milestone_tag = f"🎯{next_target}마리(x2)"
                else:
                    milestone_tag = f"👑MAX x{mult}"

                text_layout = (
                    f"{cat['name']} ({cat['count']}마리) [+{format_number(real_cps_per_cat)}/초 | {milestone_tag}]\n"
                    f"💰1마리 {cost_1} 츄르 | 💰10마리(우클릭) {cost_10} 츄르"
                )
                fg_color = "#000000" if self.data.churu >= cat["cost"] else "#A0A0A0"
                self.shop_buttons[key].config(
                    text=text_layout, fg=fg_color, activeforeground=fg_color
                )

        # 열려 있는 팝업이 있다면 함께 갱신
        self.refresh_customize_popup()
        self.refresh_achievement_popup()
