# screens/upgrade_screen.py
import tkinter as tk
from config import CLICK_SYNERGY_BONUS, CLICK_SYNERGY_STEP
from core.game_data import format_number


class UpgradeShopScreen(tk.Frame):
    """특별 업그레이드 상점 화면 컴포넌트"""

    # ==========================================
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ==========================================
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#F0F8FF")
        self.controller = controller
        self.data = controller.data
        self.upg_buttons = {}
        self.upg_labels = {}
        self.create_widgets()

    def create_widgets(self):
        # --- [영역 1] 상단 타이틀 · 보유 츄르 · 종합 효율 · 무료 강화권 안내 ---
        self.upg_title = tk.Label(
            self, text="🛠️ 쓰다듬기 파워 & 스텔스 강화 상점 🛠️",
            font=("Malgun Gothic", 15, "bold"), bg="#F0F8FF", fg="#4682B4",
        )
        self.upg_title.pack(pady=15)

        self.label_upg_churu = tk.Label(
            self, text="", font=("Malgun Gothic", 14, "bold"),
            bg="#F0F8FF", fg="#D2691E",
        )
        self.label_upg_churu.pack(pady=5)

        self.label_power = tk.Label(
            self, text="", font=("Malgun Gothic", 10, "bold"),
            bg="#F0F8FF", fg="#2E8B57", justify=tk.CENTER
        )
        self.label_power.pack(pady=2)

        self.label_corp_card = tk.Label(
            self, text="", font=("Malgun Gothic", 9, "bold"),
            bg="#F0F8FF", fg="#C71585",
        )
        self.label_corp_card.pack(pady=(2, 0))

        # --- [영역 2] 중앙 업그레이드 항목 리스트 (3줄 버튼 + 우측 레벨) ---
        upg_list_frame = tk.Frame(self, bg="#F0F8FF")
        upg_list_frame.pack(pady=6)

        for i, (key, upg) in enumerate(self.data.upgrades.items()):
            btn = tk.Button(
                upg_list_frame, text="", font=("Malgun Gothic", 9, "bold"),
                width=50, height=3, bg="#FFFFFF",
                command=lambda k=key: self.controller.handle_upgrade_buy(k),
            )
            btn.grid(row=i, column=0, pady=5, padx=5)
            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_upgrade_corp_card(k))

            self.upg_buttons[key] = btn

        # --- [영역 3] 하단 메인 화면 복귀 버튼 ---
        self.btn_back_main = tk.Button(
            self, text="🔙 메인 화면으로 돌아가기", font=("Malgun Gothic", 11, "bold"),
            bg="#708090", fg="#FFFFFF", activebackground="#2F4F4F",
            width=25, height=2, command=self.controller.show_main_screen,
        )
        self.btn_back_main.pack(pady=10)
    # ==========================================
    # 2. UI 실시간 갱신
    # ==========================================

    def update_ui(self):
        self.label_upg_churu.config(
            text=f"🐾 보유 츄르: {format_number(self.data.churu)} 개")

        catnip_bonus = self.data.get_catnip_bonus_pct()
        rebirth_pct = int(self.data.total_rebirth_bonus * 100)
        stealth_pct = int(round(self.data.get_stealth_efficiency() * 100))
        tray_pct = int(round(self.data.get_tray_efficiency() * 100))

        total_click_lvl = self.data.upgrades["glove"]["level"] + \
            self.data.upgrades["massage"]["level"]
        synergy_pct = int(
            round(((total_click_lvl // CLICK_SYNERGY_STEP) * CLICK_SYNERGY_BONUS) * 100))

        self.label_power.config(
            text=(
                f"최종 클릭 파워: {format_number(self.data.click_power)} 🔥 (합산 시너지 +{synergy_pct}%) | 환생: +{rebirth_pct}% 🔮\n"
                f"스텔스: {stealth_pct}% 💼 | 트레이: {tray_pct}% ⏲️ | 캣닙: +{catnip_bonus}% 🌿"
            )
        )

        has_corp_card = self.data.get_total_corp_cards() > 0
        if has_corp_card:
            temp_note = f" + 임시 {self.data.temp_corp_cards}장(종료 시 소멸!)" if self.data.temp_corp_cards > 0 else ""
            self.label_corp_card.config(
                text=f"🎫 무료 강화권 {self.data.corp_cards}장{temp_note} 보유 중 — 항목 [우클릭] 시 무료 강화!",
                fg="#C71585"
            )
        else:
            self.label_corp_card.config(
                text="🎫 무료 강화권: 미보유 (출석 보상으로 획득 가능)", fg="#888888")

        for key, upg in self.data.upgrades.items():
            keep_tag = " [환생 유지]" if upg.get("keep_on_rebirth") else ""

            if self.data.is_upgrade_maxed(key):
                max_note = f" (효율 {stealth_pct}%)" if key == "overtime" else (
                    f" (효율 {tray_pct}%)" if key == "feeder" else "")
                self.upg_buttons[key].config(
                    text=f"{upg['name']}{keep_tag}\n✨ 최고 레벨 달성 완료{max_note}\n👑 더 이상 강화할 수 없습니다",
                    fg="#2E8B57", bg="#E8F5E9", state=tk.DISABLED
                )
                continue

            can_afford = self.data.churu >= upg["cost"]
            fg_color = "#000000" if can_afford else (
                "#C71585" if has_corp_card else "#A0A0A0")

            if "power_add" in upg:
                real_gain, cur_m, next_m, next_target, next_m_val = self.data.get_click_upgrade_next_gain(
                    key)
                if next_m > cur_m:
                    m_tag = f" 🔥다음 x{next_m} 돌파!"
                elif next_target:
                    m_tag = f" | 🎯{next_target}Lv(x{next_m_val})"
                else:
                    m_tag = f" | 👑MAX x{cur_m}"
                extra_hint = f"클릭 파워 +{format_number(real_gain)} 증가{m_tag}"
            elif key == "overtime":
                lvl = upg["level"]
                next_target = ((lvl // 10) + 1) * 10
                m_tag = " 🔥다음 +12% 돌파!" if (lvl +
                                            1) == next_target else f" | 🎯{next_target}Lv(+12%)"
                extra_hint = f"스텔스 효율 +{12 if (lvl + 1) % 10 == 0 else 2}% (현재 {stealth_pct}%){m_tag}"
            elif key == "feeder":
                lvl = upg["level"]
                next_target = ((lvl // 10) + 1) * 10
                m_tag = " 🔥다음 +18% 돌파!" if (lvl +
                                            1) == next_target else f" | 🎯{next_target}Lv(+18%)"
                extra_hint = f"트레이 효율 +{18 if (lvl + 1) % 10 == 0 else 3}% (현재 {tray_pct}%){m_tag}"
            elif key == "catnip":
                lvl = upg["level"]
                next_target = ((lvl // 5) + 1) * 5
                m_tag = " 🔥다음 +30% 돌파!" if (lvl +
                                            1) == next_target else f" | 🎯{next_target}Lv(+30%)"
                extra_hint = f"CPS & 클릭 +{30 if (lvl + 1) % 5 == 0 else 5}% (현재 +{catnip_bonus}%){m_tag}"
            else:
                extra_hint = upg.get("hint", "")

            card_tag = "  |  💳 우클릭 무료 강화" if has_corp_card else ""
            self.upg_buttons[key].config(
                text=f"{upg['name']}{keep_tag}\n{extra_hint}\n💰 비용: {format_number(upg['cost'])} 츄르{card_tag}",
                fg=fg_color, bg="#FFF0F5" if (
                    has_corp_card and not can_afford) else "#FFFFFF",
                activeforeground=fg_color, activebackground="#F0F8FF", state=tk.NORMAL
            )
