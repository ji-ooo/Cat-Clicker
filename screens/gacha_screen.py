# screens/gacha_screen.py
import tkinter as tk
from core.game_data import format_number
from screens.ui_helpers import AutoResetLabel


class GachaScreen(tk.Frame):
    """황금 츄르 룰렛 & 보석금(저주 해제) 화면 컴포넌트"""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FFF0F5")
        self.controller = controller
        self.data = controller.data

        self.bet_percent = tk.IntVar(value=10)
        self.bet_amount_var = tk.StringVar(value="0")
        self._is_syncing = False  # 슬라이더 <-> 입력창 무한 루프 방지 플래그

        self.create_widgets()

    def create_widgets(self):
        self.title_label = tk.Label(
            self,
            text="🎰 행운의 황금 츄르 룰렛 🎰",
            font=("Malgun Gothic", 16, "bold"),
            bg="#FFF0F5",
            fg="#C71585",
        )
        self.title_label.pack(pady=(12, 4))

        self.label_churu = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 14, "bold"),
            bg="#FFF0F5",
            fg="#D2691E",
        )
        self.label_churu.pack(pady=2)

        info_frame = tk.LabelFrame(
            self,
            text="📜 룰렛 배당 안내 (소소한 유저 우세)",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF",
            fg="#8B008B",
            padx=10,
            pady=5
        )
        info_frame.pack(fill=tk.X, padx=25, pady=4)

        self.label_odds = tk.Label(
            info_frame,
            text="",
            font=("Malgun Gothic", 9),
            bg="#FFFFFF",
            fg="#333333",
            justify=tk.LEFT
        )
        self.label_odds.pack(anchor="w")

        bet_frame = tk.LabelFrame(
            self,
            text="💰 베팅 금액 설정",
            font=("Malgun Gothic", 10, "bold"),
            bg="#FFF0F5",
            fg="#4B0082",
            padx=15,
            pady=6
        )
        bet_frame.pack(fill=tk.X, padx=25, pady=4)

        slider_row = tk.Frame(bet_frame, bg="#FFF0F5")
        slider_row.pack(fill=tk.X, pady=(0, 2))

        pct_info_frame = tk.Frame(
            slider_row, bg="#FFF0F5", width=52, height=36)
        pct_info_frame.pack(side=tk.LEFT)
        pct_info_frame.pack_propagate(False)

        tk.Label(
            pct_info_frame,
            text="비율(%)",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFF0F5",
            fg="#4B0082"
        ).pack()

        self.label_pct_val = tk.Label(
            pct_info_frame,
            text="10%",
            font=("Malgun Gothic", 10, "bold"),
            bg="#FFF0F5",
            fg="#008B8B"
        )
        self.label_pct_val.pack()

        tk.Button(
            slider_row,
            text="◀",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFE4E1",
            fg="#4B0082",
            width=2,
            cursor="hand2",
            command=lambda: self.step_percent(-1)
        ).pack(side=tk.LEFT, padx=(6, 3))

        self.slider = tk.Scale(
            slider_row,
            from_=1,
            to=100,
            orient=tk.HORIZONTAL,
            variable=self.bet_percent,
            showvalue=False,
            bg="#FFF0F5",
            highlightthickness=0,
            command=self.on_slider_change
        )
        self.slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        tk.Button(
            slider_row,
            text="▶",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFE4E1",
            fg="#4B0082",
            width=2,
            cursor="hand2",
            command=lambda: self.step_percent(1)
        ).pack(side=tk.LEFT, padx=(3, 0))

        quick_frame = tk.Frame(bet_frame, bg="#FFF0F5")
        quick_frame.pack(fill=tk.X, pady=3)
        for pct in (10, 35, 70, 100):
            is_risk = (pct >= 35)
            tk.Button(
                quick_frame,
                text=f"{pct}%",
                font=("Malgun Gothic", 8, "bold"),
                bg="#FFDAB9" if is_risk else "#E0FFFF",
                fg="#8B0000" if is_risk else "#008B8B",
                width=6,
                command=lambda p=pct: self.set_percent(p)
            ).pack(side=tk.LEFT, expand=True, padx=2)

        entry_row = tk.Frame(bet_frame, bg="#FFF0F5")
        entry_row.pack(fill=tk.X, pady=(4, 2))

        tk.Label(entry_row, text="직접 입력:", font=("Malgun Gothic", 9, "bold"),
                 bg="#FFF0F5").pack(side=tk.LEFT)

        self.entry_bet = tk.Entry(
            entry_row,
            textvariable=self.bet_amount_var,
            font=("Malgun Gothic", 10, "bold"),
            justify=tk.RIGHT,
            width=18
        )
        self.entry_bet.pack(side=tk.LEFT, padx=6, fill=tk.X, expand=True)
        self.entry_bet.bind("<KeyRelease>", self.on_entry_change)

        tk.Label(entry_row, text="츄르", font=("Malgun Gothic", 9, "bold"),
                 bg="#FFF0F5").pack(side=tk.LEFT)

        self.label_risk = tk.Label(
            bet_frame,
            text="",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFF0F5",
            fg="#FF0000"
        )
        self.label_risk.pack(pady=(2, 0))

        self.btn_spin = tk.Button(
            self,
            text="🎲 룰렛 돌리기!",
            font=("Malgun Gothic", 12, "bold"),
            bg="#FF1493",
            fg="#FFFFFF",
            activebackground="#C71585",
            height=1,
            command=self.on_spin_click
        )
        self.btn_spin.pack(fill=tk.X, padx=25, pady=(5, 2))

        self.btn_bonus_spin = tk.Button(
            self,
            text="",
            font=("Malgun Gothic", 9, "bold"),
            bg="#2E8B57",
            fg="#FFFFFF",
            activebackground="#1E6B40",
            height=1,
            command=self.on_bonus_spin_click
        )
        self.btn_bonus_spin.pack(fill=tk.X, padx=25, pady=(0, 4))

        self.label_result = AutoResetLabel(
            self,
            default_text="베팅 금액을 정하고 룰렛을 돌려보세요!",
            default_fg="#333333",
            default_bg="#FFFFFF",
            font=("Malgun Gothic", 10, "bold"),
            relief=tk.GROOVE,
            bd=2,
            height=3,
            wraplength=380
        )
        self.label_result.pack(fill=tk.X, padx=25, pady=4)

        self.bail_frame = tk.Frame(self, bg="#FFF0F5")
        self.bail_frame.pack(fill=tk.X, padx=25, pady=3)

        self.btn_pay_bail = tk.Button(
            self.bail_frame,
            text="",
            font=("Malgun Gothic", 10, "bold"),
            bg="#DC143C",
            fg="#FFFFFF",
            activebackground="#8B0000",
            height=2,
            command=self.controller.handle_pay_bail
        )

        self.btn_back = tk.Button(
            self,
            text="🔙 메인 화면으로 돌아가기",
            font=("Malgun Gothic", 10, "bold"),
            bg="#708090",
            fg="#FFFFFF",
            activebackground="#2F4F4F",
            height=1,
            command=self.controller.show_main_screen
        )
        self.btn_back.pack(fill=tk.X, padx=25, pady=(4, 10))

    # --- 슬라이더 & 입력창 동기화 로직 ---

    def set_percent(self, pct):
        self.bet_percent.set(pct)
        self.on_slider_change(pct)

    def step_percent(self, delta):
        new_pct = max(1, min(100, self.bet_percent.get() + delta))
        self.set_percent(new_pct)

    def on_slider_change(self, val):
        if self._is_syncing:
            return
        self._is_syncing = True
        try:
            pct = int(float(val))
            amount = round(self.data.churu * (pct / 100.0), 2)
            self.bet_amount_var.set(
                str(int(amount)) if amount.is_integer() else f"{amount:.2f}")
            self.update_risk_warning(pct)
        finally:
            self._is_syncing = False

    def on_entry_change(self, event=None):
        if self._is_syncing:
            return
        self._is_syncing = True
        try:
            raw = self.bet_amount_var.get().replace(",", "").strip()
            amount = float(raw) if raw else 0.0
            if self.data.churu > 0:
                pct = int(min(100, max(0, (amount / self.data.churu) * 100)))
            else:
                pct = 0
            self.bet_percent.set(max(1, pct))
            self.update_risk_warning(pct)
        except ValueError:
            self.label_risk.config(text="⚠️ 올바른 숫자를 입력해 주세요.")
        finally:
            self._is_syncing = False

    def update_risk_warning(self, pct):
        if hasattr(self, "label_pct_val"):
            self.label_pct_val.config(
                text=f"{pct}%",
                fg="#FF0000" if pct >= 35 else "#008B8B"
            )

        if pct >= 35:
            self.label_risk.config(
                text="⚠️ 위험 구간(35%↑): 0.6% 확률로 환생 강등 페널티 발동!",
                fg="#FF0000"
            )
        else:
            self.label_risk.config(
                text="🛡️ 안전 구간(35% 미만): 환생 강등 페널티가 면제됩니다.",
                fg="#2E8B57"
            )

    def on_spin_click(self):
        if self.controller.is_gacha_spinning:
            return

        try:
            raw = self.bet_amount_var.get().replace(",", "").strip()
            bet_amount = float(raw)
        except ValueError:
            self.label_result.show_temp(
                text="⚠️ 베팅 금액을 숫자로 정확히 입력해 주세요!",
                fg="#FF0000",
                duration_ms=2500
            )
            return

        # 1. 선결제 검증 및 즉시 차감
        start_res = self.controller.handle_gacha_start(bet_amount)
        if start_res.get("status") != "started":
            self.label_result.show_temp(
                text="⚠️ 베팅 금액이 올바르지 않거나 츄르가 부족하다냥!",
                fg="#FF0000",
                duration_ms=2500
            )
            return

        # 2. 쿨타임 잠금 시작
        self.btn_spin.config(
            text="⏳ 룰렛 돌아가는 중... (잠시 대기)",
            state=tk.DISABLED,
            bg="#A9A9A9"
        )
        self.btn_bonus_spin.config(state=tk.DISABLED, bg="#A9A9A9")
        self.label_result.show_temp(
            text="🎰 두근두근... 운명의 룰렛이 돌아가고 있다냥!",
            fg="#8B008B",
            bg="#FFF8DC",
            duration_ms=None
        )

        # 3. 1.5초 뒤 결과 판정 호출
        confirmed_bet = start_res["bet"]
        confirmed_ratio = start_res["bet_ratio"]
        self.after(1500, lambda: self._finish_spin(
            confirmed_bet, confirmed_ratio))

    def _finish_spin(self, bet_amount, bet_ratio):
        res = self.controller.handle_gacha_finish(bet_amount, bet_ratio)

        # 버튼 상태 복구
        self.btn_spin.config(
            text="🎲 룰렛 돌리기!",
            state=tk.NORMAL,
            bg="#FF1493"
        )

        if not res:
            return

        status = res["status"]
        bet_str = format_number(res["bet"])
        pay_str = format_number(res.get("payout", 0))
        actual_mult = round(res.get("payout", 0) /
                            res["bet"], 2) if res["bet"] > 0 else 0

        if status == "jackpot":
            self.label_result.show_temp(
                text=f"🎰 [대박 당첨!! {actual_mult}배] 🎰\n{bet_str} 츄르를 걸어 {pay_str} 츄르를 획득했다냥!!",
                fg="#FF1493", bg="#FFF8DC", duration_ms=3500
            )
        elif status == "win":
            self.label_result.show_temp(
                text=f"🎉 [성공! {actual_mult}배] 🎉\n{bet_str} 츄르를 걸어 {pay_str} 츄르를 획득했다냥!",
                fg="#2E8B57", bg="#F0FFF0", duration_ms=3500
            )
        elif status == "draw":
            self.label_result.show_temp(
                text=f"😐 [본전! 1.0배]\n베팅한 {bet_str} 츄르를 그대로 돌려받았다냥.",
                fg="#4682B4", bg="#F0F8FF", duration_ms=3500
            )
        elif status == "lose":
            self.label_result.show_temp(
                text=f"💸 [아쉬운 실패... 0.25배]\n{bet_str} 츄르 중 {pay_str} 츄르만 건졌다냥...",
                fg="#696969", bg="#F5F5F5", duration_ms=3500
            )
        elif status == "cursed":
            bail_str = format_number(res["bail_cost"])
            self.label_result.show_temp(
                text=f"💀 [극악 페널티 발동! 환생 1단계 임시 강등] 💀\n보석금 {bail_str} 츄르를 내야 원래 단계로 복귀합니다!",
                fg="#FFFFFF", bg="#8B0000", duration_ms=3500
            )
        elif status == "bankrupt":
            self.label_result.show_temp(
                text=f"💀 [극악 페널티 발동! 전 재산 파산] 💀\n고양이들이 츄르 창고를 전부 털어갔다냥... (0 츄르)",
                fg="#FFFFFF", bg="#000000", duration_ms=3500
            )
        elif status == "demoted":
            new_t = res.get("new_tier", 0)
            self.label_result.show_temp(
                text=f"💥 [치명적 페널티! 환생 1단계 영구 강등] 💥\n저주 상태에서 또 당첨되어 {new_t}단계로 영구 하락했다냥...!",
                fg="#FFFFFF", bg="#4B0000", duration_ms=4500
            )

        # 룰렛 후 현재 보유량 기준으로 슬라이더 비율 금액 재갱신
        self.on_slider_change(self.bet_percent.get())

    def on_bonus_spin_click(self):
        if self.controller.is_gacha_spinning:
            return

        start_res = self.controller.handle_bonus_gacha_start()
        if start_res.get("status") != "started":
            self.label_result.show_temp(
                text="⚠️ 보유 중인 성과금 티켓이 없다냥!",
                fg="#FF0000",
                duration_ms=2500
            )
            return

        self.btn_spin.config(state=tk.DISABLED, bg="#A9A9A9")
        self.btn_bonus_spin.config(state=tk.DISABLED, bg="#A9A9A9")
        self.label_result.show_temp(
            text="🎟️ 성과금 특별 룰렛 가동 중... (원금 차감 없음!)",
            fg="#2E8B57",
            bg="#F0FFF0",
            duration_ms=None
        )

        confirmed_bet = start_res["bet"]
        self.after(1500, lambda: self._finish_spin(confirmed_bet, 0.0))

    def update_ui(self):
        self.label_churu.config(
            text=f"🐾 보유 츄르: {format_number(self.data.churu)} 개")

        gacha_bonus = self.data.get_achievement_stat_bonuses()["gacha"]
        jackpot_mult = round(3.0 + gacha_bonus, 2)
        win_mult = round(1.5 + gacha_bonus, 2)
        bonus_tag = f" (업적 +{int(round(gacha_bonus * 100))}% 적용)" if gacha_bonus > 0 else ""

        odds_text = (
            f"• 🎰 대박 (5.0%): {jackpot_mult}배  |  🎉 성공 (40.0%): {win_mult}배{bonus_tag}\n"
            f"• 😐 본전 (20.0%): 1.0배  |  💸 실패 (34.4%): 0.25배\n"
            f"• 💀 극악 페널티 (0.6%): 35% 이상 위험 베팅 시 발동!"
        )
        self.label_odds.config(text=odds_text)

        is_spinning = self.controller.is_gacha_spinning
        if is_spinning:
            self.btn_spin.config(
                text="⏳ 룰렛 돌아가는 중... (잠시 대기)",
                state=tk.DISABLED,
                bg="#A9A9A9"
            )
        else:
            self.btn_spin.config(
                text="🎲 룰렛 돌리기!",
                state=tk.NORMAL,
                bg="#FF1493"
            )

        total_tickets = self.data.get_total_bonus_gacha()
        if total_tickets > 0 and not is_spinning:
            preview_amt = format_number(
                max(100.0, round(self.data.churu * 0.20, 2)))
            temp_tag = f" [임시 {self.data.temp_bonus_gacha_tickets}장 종료 시 소멸!]" if self.data.temp_bonus_gacha_tickets > 0 else ""
            self.btn_bonus_spin.config(
                text=f"🎟️ 성과금 룰렛 돌리기 ({preview_amt} 규모 무료 / {total_tickets}장{temp_tag})",
                state=tk.NORMAL,
                bg="#2E8B57"
            )
        elif not is_spinning:
            self.btn_bonus_spin.config(
                text="🎟️ 성과금 티켓 미보유 (출석 보상으로 획득)",
                state=tk.DISABLED,
                bg="#BDBDBD"
            )

        if self.data.is_cursed:
            bail_cost = self.data.get_bail_cost()
            eff_tier = self.data.get_effective_rebirth_tier()
            self.btn_pay_bail.config(
                text=f"💸 보석금 납부하고 복구하기 ({format_number(bail_cost)} 츄르)\n[현재 저주 상태: {self.data.rebirth_tier}단계 → {eff_tier}단계로 하락 중]"
            )
            if not self.btn_pay_bail.winfo_ismapped():
                self.btn_pay_bail.pack(fill=tk.X)
        else:
            if self.btn_pay_bail.winfo_ismapped():
                self.btn_pay_bail.pack_forget()
