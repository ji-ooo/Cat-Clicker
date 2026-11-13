# screens/stealth_screen.py
import tkinter as tk
from game_data import format_number
from screens.ui_helpers import ChuruHoverLabel, AutoResetLabel


class StealthScreen(tk.Frame):
    """보안 모드 (퇴근길 이마트/다이소 장보기 메모 위장) 화면 컴포넌트"""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FFFFFF")
        self.controller = controller
        self.data = controller.data
        self.cat_buttons = {}
        self.upg_buttons = {}

        self.cat_map = {
            "cheese": "모짜렐라",
            "samsek": "삼겹살 벌집",
            "black": "블랙타이거 새우"
        }

        self.name_map = {
            "glove": "주방용 청소 고무장갑",
            "massage": "가성비 어깨 안마기",
            "overtime": "맥심 커피믹스 대용량 박스",
            "feeder": "디지털 주방 타이머",
            "catnip": "베란다 미니 화분 상토 분갈이용",
        }

        self.is_churu_hovered = False
        self.is_rebirth_hovered = False

        self._payback_reset_id = None

        self.create_widgets()

    def create_widgets(self):
        # ==========================================
        # 1. 상단 컨트롤 구역 (영수증 합산 금액 및 멤버십/위약금 위장)
        # ==========================================
        top_frame = tk.Frame(self, bg="#FFFFFF")
        top_frame.pack(fill=tk.X, padx=15, pady=(5, 2))

        self.label_hidden_churu = ChuruHoverLabel(
            top_frame,
            data=self.data,
            normal_fmt="● 이마트/다이소 합산 영수증: {} 원",
            hover_fmt="{} 원",
            font=("Malgun Gothic", 9),
            bg="#FFFFFF",
            fg="#666666",
            width=36,
            anchor="w",
            justify=tk.LEFT
        )
        self.label_hidden_churu.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.btn_hidden_rebirth = tk.Button(
            top_frame,
            text="",
            font=("Malgun Gothic", 9),
            bg="#FFFFFF",
            activebackground="#FFFFFF",
            bd=0,
            highlightthickness=0,
            width=26,
            justify=tk.RIGHT,
            command=self.on_top_right_btn_click
        )
        self.btn_hidden_rebirth.pack(side=tk.RIGHT, padx=2)

        self.btn_hidden_rebirth.bind("<Enter>", self.on_rebirth_enter)
        self.btn_hidden_rebirth.bind("<Leave>", self.on_rebirth_leave)

        # ==========================================
        # 1-2. 🎰 [스텔스 가챠 위장] 영수증 페이백 응모 한 줄 메뉴
        # ==========================================
        payback_frame = tk.Frame(self, bg="#FFFFFF")
        payback_frame.pack(fill=tk.X, padx=15, pady=(0, 3))

        self.label_payback_status = AutoResetLabel(
            payback_frame,
            default_text="▶ [이벤트] 영수증 페이백 응모:",
            default_fg="#555555",
            default_bg="#FFFFFF",
            font=("Malgun Gothic", 9),
            anchor="w"
        )
        self.label_payback_status.pack(side=tk.LEFT)

        for pct in (10, 50, 100):
            btn = tk.Button(
                payback_frame,
                text=f"[{pct}%]",
                font=("Malgun Gothic", 9, "bold"),
                bg="#FFFFFF",
                activebackground="#F0F0F0",
                fg="#FF8C00" if pct >= 50 else "#4682B4",
                bd=0,
                highlightthickness=0,
                cursor="hand2",
                command=lambda p=pct: self.on_stealth_gacha(p)
            )
            btn.pack(side=tk.LEFT, padx=3)

        separator1 = tk.Frame(self, height=1, bg="#E0E0E0")
        separator1.pack(fill=tk.X, pady=3)

        # ==========================================
        # 2. 🥩 마트 신선식품 코너 장보기 (고양이 영입 위장)
        # ==========================================
        cat_zone = tk.Frame(self, bg="#FFFFFF")
        cat_zone.pack(fill=tk.X, padx=15, pady=2)

        cat_title = tk.Label(cat_zone, text="이마트", font=(
            "Malgun Gothic", 9, "bold"), bg="#FFFFFF", fg="#FF8C00", anchor="w")
        cat_title.pack(fill=tk.X, pady=(0, 2))

        for key, cat in self.data.cats.items():
            display_name = self.cat_map.get(key, cat['name'])

            btn = tk.Button(
                cat_zone,
                text=f"  [ ] {display_name} / {cat['cost']}",
                font=("Malgun Gothic", 9),
                bg="#FFFFFF",
                activebackground="#FFFFFF",
                fg="#000000",
                bd=0,
                highlightthickness=0,
                anchor="w",
                cursor="hand2",
                command=lambda k=key: self.controller.handle_buy(k)
            )
            btn.pack(fill=tk.X, pady=1)

            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_buy_ten(k))
            self.cat_buttons[key] = btn

        separator2 = tk.Frame(self, height=1, bg="#E0E0E0")
        separator2.pack(fill=tk.X, pady=3)

        # ==========================================
        # 3. 🧼 다이소 생필품 구매 목록 (업그레이드 위장)
        # ==========================================
        btn_zone = tk.Frame(self, bg="#FFFFFF")
        btn_zone.pack(fill=tk.X, padx=15, pady=2)

        upg_title = tk.Label(btn_zone, text="다이소", font=(
            "Malgun Gothic", 9, "bold"), bg="#FFFFFF", fg="#DC143C", anchor="w")
        upg_title.pack(fill=tk.X, pady=(0, 2))

        for key, upg in self.data.upgrades.items():
            display_name = self.name_map.get(key, upg['name'])

            btn = tk.Button(
                btn_zone,
                text=f"  [ ] {display_name} / {upg['cost']}",
                font=("Malgun Gothic", 9),
                bg="#FFFFFF",
                activebackground="#FFFFFF",
                fg="#000000",
                bd=0,
                highlightthickness=0,
                anchor="w",
                cursor="hand2",
                command=lambda k=key: self.controller.handle_upgrade_buy(k)
            )
            btn.pack(fill=tk.X, pady=1)
            self.upg_buttons[key] = btn

        separator3 = tk.Frame(self, height=1, bg="#E0E0E0")
        separator3.pack(fill=tk.X, pady=3)

        # ==========================================
        # 4. 📝 진짜 자유로운 낙서용 가짜 메모장 구역
        # ==========================================
        self.fake_text = tk.Text(
            self,
            font=("Malgun Gothic", 10),
            bd=0,
            highlightthickness=0,
            wrap=tk.WORD,
            padx=15,
            pady=5
        )
        self.fake_text.pack(fill=tk.BOTH, expand=True)

        self.fake_text.insert(tk.END, "# TODO\n")
        self.fake_text.insert(tk.END, "## 지난 주 금요일 메일 취합 회신 (중요 메일함)\n")
        self.fake_text.insert(tk.END, "## ")

    # ==========================================
    # 💡 스텔스 가챠 & 보석금(위약금) 핸들러
    # ==========================================
    def on_stealth_gacha(self, pct):
        if getattr(self, "is_stealth_spinning", False):
            return

        # 이전 결과 초기화 타이머가 돌고 있다면 취소
        if getattr(self, "_payback_reset_id", None):
            self.after_cancel(self._payback_reset_id)
            self._payback_reset_id = None

        bet_amount = round(self.data.churu * (pct / 100.0), 2)
        start_res = self.controller.handle_gacha_start(bet_amount)
        if start_res.get("status") != "started":
            self.label_payback_status.config(
                text="▶ [이벤트] 영수증 금액 부족 (응모 불가)", fg="#A0A0A0")
            self._payback_reset_id = self.after(2000, self._reset_payback_label)
            return

        self.is_stealth_spinning = True
        self.label_payback_status.config(
            text="▶ [이벤트] 영수증 포인트 조회 중...", fg="#808080")

        confirmed_bet = start_res["bet"]
        confirmed_ratio = start_res["bet_ratio"]
        self.after(1500, lambda: self._finish_stealth_gacha(confirmed_bet, confirmed_ratio))

    def _finish_stealth_gacha(self, bet_amount, bet_ratio):
        self.is_stealth_spinning = False
        res = self.controller.handle_gacha_finish(bet_amount, bet_ratio)
        if not res:
            return

        status = res["status"]
        pay_str = format_number(res.get("payout", 0))

        if status == "jackpot":
            self.label_payback_status.config(
                text=f"▶ [당첨!] 300% 페이백 (+{pay_str}원):", fg="#2E8B57")
        elif status == "win":
            self.label_payback_status.config(
                text=f"▶ [성공] 150% 페이백 (+{pay_str}원):", fg="#2E8B57")
        elif status == "draw":
            self.label_payback_status.config(
                text=f"▶ [반환] 100% 원금 반환 ({pay_str}원):", fg="#4682B4")
        elif status == "lose":
            self.label_payback_status.config(
                text=f"▶ [미당첨] 25% 부분 환급 ({pay_str}원):", fg="#808080")
        elif status == "cursed":
            self.label_payback_status.config(
                text="▶ [경고!] 멤버십 등급 보류 (위약금 발생):", fg="#DC143C")
        elif status == "bankrupt":
            self.label_payback_status.config(
                text="▶ [소멸] 포인트 전액 만료 처리:", fg="#DC143C")

        self._payback_reset_id = self.after(3000, self._reset_payback_label)

    def _reset_payback_label(self):
        self._payback_reset_id = None
        if not getattr(self, "is_stealth_spinning", False):
            self.label_payback_status.config(
                text="▶ [이벤트] 영수증 페이백 응모:", fg="#555555")


    def on_top_right_btn_click(self):
        # 저주 상태일 때는 위약금(보석금) 납부 버튼으로 동작
        if self.data.is_cursed:
            self.controller.handle_pay_bail()
        else:
            self.controller.handle_rebirth()

    # ==========================================
    # 💡 마우스 호버 이벤트 핸들러
    # ==========================================
    def on_rebirth_enter(self, event):
        self.is_rebirth_hovered = True
        if not self.data.is_cursed and hasattr(self.data, 'check_next_rebirth_milestone'):
            can_rebirth, milestone = self.data.check_next_rebirth_milestone()
            if can_rebirth == False and milestone is not None:
                required_total = int(milestone["req_churu"])
                self.btn_hidden_rebirth.config(
                    text=f"{format_number(required_total)} 원")

    def on_rebirth_leave(self, event):
        self.is_rebirth_hovered = False
        self.update_ui()

    def update_ui(self):
        """보안 모드용 실시간 데이터 및 버튼 텍스트 동기화"""
        self.label_hidden_churu.refresh()

        # 저주(임시 강등) 상태일 때 상단 우측 버튼을 위약금 납부로 위장
        if self.data.is_cursed:
            bail_cost = self.data.get_bail_cost()
            can_pay = self.data.churu >= bail_cost
            base_text = f"[!] 위약금 납부 ({format_number(bail_cost)}원)"
            state_val = tk.NORMAL if can_pay else tk.DISABLED
            fg_val = "#DC143C" if can_pay else "#A9A9A9"
            cursor_val = "hand2" if can_pay else ""
            self.btn_hidden_rebirth.config(
                text=base_text, state=state_val, fg=fg_val, activeforeground=fg_val, cursor=cursor_val
            )
        elif hasattr(self.data, 'check_next_rebirth_milestone'):
            can_rebirth, _ = self.data.check_next_rebirth_milestone()

            if can_rebirth == "max_tier":
                base_text = "[VIP BLACK 산정 완료]"
                state_val = tk.DISABLED
                fg_val = "#808080"
                cursor_val = ""
            elif can_rebirth:
                base_text = "[!] 신세계 멤버십 등급 갱신"
                state_val = tk.NORMAL
                fg_val = "#FF8C00"
                cursor_val = "hand2"
            else:
                base_text = "[-] 멤버십 실적 산정 중"
                state_val = tk.DISABLED
                fg_val = "#A9A9A9"
                cursor_val = ""

            if not (self.is_rebirth_hovered and can_rebirth == False):
                self.btn_hidden_rebirth.config(
                    text=base_text, state=state_val, fg=fg_val, activeforeground=fg_val, cursor=cursor_val
                )

        # 1. 고양이 영입 버튼 실시간 수량 갱신
        for key, cat in self.data.cats.items():
            btn = self.cat_buttons.get(key)
            if btn:
                display_name = self.cat_map.get(key, cat['name'])
                cost_1 = format_number(cat["cost"])
                cost_10 = format_number(cat["cost_ten"])
                mult, next_target = self.data.get_cat_milestone_info(cat["count"])

                # 장보기 수량/목표 위장 포맷 (예: 12/25개, x2)
                if next_target:
                    count_str = f"{cat['count']}/{next_target}개" + (f", x{mult}" if mult > 1 else "")
                else:
                    count_str = f"{cat['count']}개, MAX x{mult}"

                if self.data.churu >= cat["cost"]:
                    btn.config(
                        text=f"  [ ] {display_name} ({count_str}) / {cost_1} | 우: {cost_10}",
                        fg="#000000", activeforeground="#000000"
                    )
                else:
                    btn.config(
                        text=f"  [X] {display_name} ({count_str}) / {cost_1} | 우: {cost_10}",
                        fg="#A0A0A0", activeforeground="#A0A0A0"
                    )
                    
        # 2. 업그레이드 버튼 실시간 수량 갱신
        for key, upg in self.data.upgrades.items():
            btn = self.upg_buttons.get(key)
            if btn:
                display_name = self.name_map.get(key, upg['name'])
                if self.data.is_upgrade_maxed(key):
                    btn.config(
                        text=f"  [V] {display_name} (구매 완료 / MAX)", fg="#2E8B57", activeforeground="#2E8B57")
                elif self.data.churu >= upg["cost"]:
                    btn.config(
                        text=f"  [ ] {display_name} ({upg['level']}개) / {format_number(upg['cost'])}", fg="#000000", activeforeground="#000000")
                else:
                    btn.config(
                        text=f"  [X] {display_name} ({upg['level']}개) / {format_number(upg['cost'])}", fg="#A0A0A0", activeforeground="#A0A0A0")

