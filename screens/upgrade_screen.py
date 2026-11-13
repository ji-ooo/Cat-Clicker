# screens/upgrade_screen.py
import tkinter as tk
from game_data import format_number


class UpgradeShopScreen(tk.Frame):
    """특별 업그레이드 상점 화면 컴포넌트"""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#F0F8FF")
        self.controller = controller
        self.data = controller.data
        self.upg_buttons = {}
        self.upg_labels = {}
        self.create_widgets()

    def create_widgets(self):
        # 상점 타이틀
        self.upg_title = tk.Label(
            self,
            text="🛠️ 쓰다듬기 파워 & 스텔스 강화 상점 🛠️",
            font=("Malgun Gothic", 15, "bold"),
            bg="#F0F8FF",
            fg="#4682B4",
        )
        self.upg_title.pack(pady=15)

        # 실시간 보유 츄르 양
        self.label_upg_churu = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 14, "bold"),
            bg="#F0F8FF",
            fg="#D2691E",
        )
        self.label_upg_churu.pack(pady=5)

        # 현재 스탯 디스플레이 정보판
        self.label_power = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 10, "bold"),
            bg="#F0F8FF",
            fg="#2E8B57",
            justify=tk.CENTER
        )
        self.label_power.pack(pady=2)

        # 업그레이드 아이템 리스트 레이아웃 프레임
        upg_list_frame = tk.Frame(self, bg="#F0F8FF")
        upg_list_frame.pack(pady=10)

        # 업그레이드 아이템 동적 버튼 생성
        for i, (key, upg) in enumerate(self.data.upgrades.items()):
            btn = tk.Button(
                upg_list_frame,
                text="",
                font=("Malgun Gothic", 10),
                width=40,
                bg="#FFFFFF",
                command=lambda k=key: self.controller.handle_upgrade_buy(k),
            )
            btn.grid(row=i, column=0, pady=6, padx=5)

            lbl = tk.Label(
                upg_list_frame,
                text="",
                font=("Malgun Gothic", 10, "bold"),
                bg="#F0F8FF",
                fg="#4682B4",
            )
            lbl.grid(row=i, column=1, padx=5)

            self.upg_buttons[key] = btn
            self.upg_labels[key] = lbl

        # 메인 화면 복귀 버튼
        self.btn_back_main = tk.Button(
            self,
            text="🔙 메인 화면으로 돌아가기",
            font=("Malgun Gothic", 11, "bold"),
            bg="#708090",
            fg="#FFFFFF",
            activebackground="#2F4F4F",
            width=25,
            command=self.controller.show_main_screen,
        )
        self.btn_back_main.pack(pady=20)

    def update_ui(self):
        """업그레이드 화면 스탯 동기화"""
        self.label_upg_churu.config(
            text=f"🐾 보유 츄르: {format_number(self.data.churu)} 개")

        current_catnip_bonus = self.data.get_catnip_bonus_pct()
        rebirth_bonus_pct = int(self.data.total_rebirth_bonus * 100)
        current_stealth_pct = int(
            round(self.data.get_stealth_efficiency() * 100))
        current_tray_pct = int(round(self.data.get_tray_efficiency() * 100))

        status_text = (
            f"최종 클릭 파워: {format_number(self.data.click_power)} 🔥 | 환생 보너스: +{rebirth_bonus_pct}% 🔮\n"
            f"스텔스: {current_stealth_pct}% 💼 | 트레이: {current_tray_pct}% ⏲️ | 캣닙: +{current_catnip_bonus}% 🌿"
        )
        self.label_power.config(text=status_text)

        # 보너스가 반영된 최종 클릭 배율 계산
        rebirth_mult = 1.0 + self.data.total_rebirth_bonus
        _, style_bonus = self.data.get_style_collection_bonus()
        ach_bonuses = self.data.get_achievement_stat_bonuses()
        total_click_mult = rebirth_mult * \
            (1.0 + style_bonus + ach_bonuses["prod"] + ach_bonuses["click"])

        for key, upg in self.data.upgrades.items():
            keep_tag = " [영구]" if upg.get("keep_on_rebirth") else ""

            if self.data.is_upgrade_maxed(key):
                max_note = f" ({current_stealth_pct}%)" if key == "overtime" else (
                    f" ({current_tray_pct}%)" if key == "feeder" else "")
                self.upg_buttons[key].config(
                    text=f"{upg['name']}{keep_tag} [MAX 달성{max_note}]",
                    fg="#2E8B57",
                    bg="#E8F5E9",
                    state=tk.DISABLED
                )
                self.upg_labels[key].config(text="MAX")
                continue

            if self.data.churu >= upg["cost"]:
                fg_color = "#000000"
                state_val = tk.NORMAL
            else:
                fg_color = "#A0A0A0"
                state_val = tk.DISABLED

            # 업그레이드별 최종 적용 수치 안내 생성
            if "power_add" in upg:
                real_gain = int(upg["power_add"] * total_click_mult)
                extra_hint = f"최종 클릭 파워 +{format_number(real_gain)} 증가 (기본 +{upg['power_add']})"
            elif key == "overtime":
                next_bonus = 12 if (upg["level"] + 1) % 10 == 0 else 2
                extra_hint = f"스텔스 효율 +{next_bonus}% (현재 {current_stealth_pct}%)"
            elif key == "feeder":
                next_bonus = 18 if (upg["level"] + 1) % 10 == 0 else 3
                extra_hint = f"트레이 효율 +{next_bonus}% (현재 {current_tray_pct}%)"
            elif key == "catnip":
                next_bonus = 25 if (upg["level"] + 1) % 5 == 0 else 5
                extra_hint = f"캣닙 CPS +{next_bonus}% (현재 +{current_catnip_bonus}%)"
            else:
                extra_hint = upg.get("hint", "")

            self.upg_buttons[key].config(
                text=f"{upg['name']}{keep_tag} ({format_number(upg['cost'])} 츄르)\n{extra_hint}",
                fg=fg_color,
                bg="#FFFFFF",
                activeforeground=fg_color,
                activebackground="#F0F8FF",
                state=state_val
            )
            self.upg_labels[key].config(text=f"Lv.{upg['level']}")
