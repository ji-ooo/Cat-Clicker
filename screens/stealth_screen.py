# screens/stealth_screen.py
import tkinter as tk
from core.game_data import format_number
from screens.ui_helpers import ChuruHoverLabel, AutoResetLabel
from config import ACHIEVEMENTS, MAX_LEAVE_TICKETS, format_achievement_reward


class StealthScreen(tk.Frame):
    """보안 모드 (노션 토글 스타일 장보기 & 업무 메모 위장) 화면 컴포넌트"""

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

        self.is_rebirth_hovered = False

        # 노션 토글 상태 (모두 기본 접힘 False)
        self.toggles = {
            "cat": False,
            "upg": False,
            "ach": False,
        }
        self._last_ach_snapshot = None

        self.create_widgets()

    def create_widgets(self):
        top_frame = tk.Frame(self, bg="#FFFFFF")
        top_frame.pack(fill=tk.X, padx=15, pady=(5, 2))

        self.label_offline_notice = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 8, "bold"),
            bg="#FFFDF0",
            fg="#B8860B",
            anchor="w",
            padx=15,
            pady=2
        )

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

        payback_frame = tk.Frame(self, bg="#FFFFFF")
        payback_frame.pack(fill=tk.X, padx=15, pady=(0, 2))

        self.label_payback_status = AutoResetLabel(
            payback_frame,
            default_text="▶ [이벤트] 페이백:",
            default_fg="#555555",
            default_bg="#FFFFFF",
            font=("Malgun Gothic", 9),
            anchor="w"
        )
        self.label_payback_status.pack(side=tk.LEFT)

        for pct in (10, 35, 70, 100):
            btn = tk.Button(
                payback_frame,
                text=f"[{pct}%]",
                font=("Malgun Gothic", 9, "bold"),
                bg="#FFFFFF",
                activebackground="#F0F0F0",
                fg="#FF8C00" if pct >= 35 else "#4682B4",
                bd=0,
                highlightthickness=0,
                cursor="hand2",
                command=lambda p=pct: self.on_stealth_gacha(p)
            )
            btn.pack(side=tk.LEFT, padx=1)

        self.btn_stealth_bonus_gacha = tk.Button(
            payback_frame,
            text="",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF",
            activebackground="#F0F0F0",
            fg="#2E8B57",
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            command=self.on_stealth_bonus_gacha
        )
        self.btn_stealth_bonus_gacha.pack(side=tk.LEFT, padx=2)

        self.btn_stealth_manual = tk.Button(
            payback_frame,
            text="[?]",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF",
            activebackground="#F0F0F0",
            fg="#888888",
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            command=self.controller.main_screen.open_manual_popup
        )
        self.btn_stealth_manual.pack(side=tk.RIGHT, padx=(2, 0))

        self.label_stealth_leave = tk.Label(
            self,
            text="",
            font=("Malgun Gothic", 9),
            bg="#FFFFFF",
            fg="#666666",
            anchor="w",
            padx=15
        )
        self.label_stealth_leave.pack(fill=tk.X, pady=(0, 3))

        tk.Frame(self, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=3)

        cat_zone = tk.Frame(self, bg="#FFFFFF")
        cat_zone.pack(fill=tk.X, padx=15, pady=1)

        self.btn_toggle_cat = tk.Button(
            cat_zone,
            text="▶ 이마트 장보기 목록",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF",
            activebackground="#F8F8F8",
            fg="#FF8C00",
            bd=0,
            highlightthickness=0,
            anchor="w",
            cursor="hand2",
            command=lambda: self.toggle_section("cat")
        )
        self.btn_toggle_cat.pack(fill=tk.X)

        self.cat_content = tk.Frame(cat_zone, bg="#FFFFFF")
        for key, cat in self.data.cats.items():
            display_name = self.cat_map.get(key, cat['name'])
            btn = tk.Button(
                self.cat_content,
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

        tk.Frame(self, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=3)

        upg_zone = tk.Frame(self, bg="#FFFFFF")
        upg_zone.pack(fill=tk.X, padx=15, pady=1)

        self.btn_toggle_upg = tk.Button(
            upg_zone,
            text="▶ 다이소 구매 목록",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF",
            activebackground="#F8F8F8",
            fg="#DC143C",
            bd=0,
            highlightthickness=0,
            anchor="w",
            cursor="hand2",
            command=lambda: self.toggle_section("upg")
        )
        self.btn_toggle_upg.pack(fill=tk.X)

        self.upg_content = tk.Frame(upg_zone, bg="#FFFFFF")
        for key, upg in self.data.upgrades.items():
            display_name = self.name_map.get(key, upg['name'])
            btn = tk.Button(
                self.upg_content,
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
            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_upgrade_corp_card(k))
            self.upg_buttons[key] = btn

        tk.Frame(self, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=3)

        ach_zone = tk.Frame(self, bg="#FFFFFF")
        ach_zone.pack(fill=tk.X, padx=15, pady=1)

        self.btn_toggle_ach = tk.Button(
            ach_zone,
            text="▶ 영수증 스탬프 미션",
            font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF",
            activebackground="#F8F8F8",
            fg="#2E8B57",
            bd=0,
            highlightthickness=0,
            anchor="w",
            cursor="hand2",
            command=lambda: self.toggle_section("ach")
        )
        self.btn_toggle_ach.pack(fill=tk.X)

        self.ach_content = tk.Frame(ach_zone, bg="#FFFFFF")
        self.ach_text = tk.Text(
            self.ach_content,
            font=("Malgun Gothic", 8),
            bg="#FAFAFA",
            fg="#444444",
            bd=0,
            highlightthickness=0,
            wrap=tk.WORD,
            height=9,
            padx=8,
            pady=4,
            cursor="arrow"
        )
        self.ach_text.pack(fill=tk.X, pady=(2, 4))
        self.ach_text.config(state=tk.DISABLED)

        tk.Frame(self, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=3)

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
    # 💡 노션 토글 섹션 제어 로직
    # ==========================================

    def toggle_section(self, key):
        self.toggles[key] = not self.toggles[key]
        is_open = self.toggles[key]

        if key == "cat":
            self.btn_toggle_cat.config(
                text=f"{'▼' if is_open else '▶'} 이마트 장보기 목록")
            if is_open:
                self.cat_content.pack(fill=tk.X, pady=(2, 2))
            else:
                self.cat_content.pack_forget()

        elif key == "upg":
            self.btn_toggle_upg.config(
                text=f"{'▼' if is_open else '▶'} 다이소 구매 목록")
            if is_open:
                self.upg_content.pack(fill=tk.X, pady=(2, 2))
            else:
                self.upg_content.pack_forget()

        elif key == "ach":
            done_cnt = len(self.data.unlocked_achievements)
            total_cnt = len(ACHIEVEMENTS)
            self.btn_toggle_ach.config(
                text=f"{'▼' if is_open else '▶'} 영수증 스탬프 미션 ({done_cnt}/{total_cnt})"
            )
            if is_open:
                self._refresh_stealth_achievements(force=True)
                self.ach_content.pack(fill=tk.X, pady=(2, 2))
            else:
                self.ach_content.pack_forget()

        self.update_ui()

    def _refresh_stealth_achievements(self, force=False):
        done_cnt = len(self.data.unlocked_achievements)
        total_cnt = len(ACHIEVEMENTS)
        arrow = "▼" if self.toggles["ach"] else "▶"
        self.btn_toggle_ach.config(
            text=f"{arrow} 영수증 스탬프 미션 ({done_cnt}/{total_cnt})"
        )

        if not self.toggles["ach"]:
            return

        snapshot = (
            done_cnt,
            int(self.data.stats.get("pet_count", 0)),
            int(self.data.stats.get("stealth_seconds", 0) // 60),
            int(self.data.churu)
        )
        if not force and snapshot == self._last_ach_snapshot:
            return
        self._last_ach_snapshot = snapshot

        lines = []
        for ach in ACHIEVEMENTS:
            done = ach["id"] in self.data.unlocked_achievements
            if ach.get("secret", False) and not done:
                lines.append("  [ ] ??? - 비밀 미션 진행 중")
                continue

            cur = self.data.stats.get(ach["stat"], 0)
            if "seconds" in ach["stat"]:
                prog = f"{int(cur // 60)}/{int(ach['goal'] // 60)}분"
            else:
                prog = f"{format_number(min(cur, ach['goal']))}/{format_number(ach['goal'])}"

            rew_txt = format_achievement_reward(ach, short=True)
            mark = "V" if done else " "
            status_txt = "완료" if done else prog
            lines.append(
                f"  [{mark}] {ach['name']} ({status_txt}) → {rew_txt}")

        yview = self.ach_text.yview()
        self.ach_text.config(state=tk.NORMAL)
        self.ach_text.delete("1.0", tk.END)
        self.ach_text.insert("1.0", "\n".join(lines))
        self.ach_text.yview_moveto(yview[0])
        self.ach_text.config(state=tk.DISABLED)

    # ==========================================
    # 💡 스텔스 가챠 & 보석금(위약금) 핸들러
    # ==========================================
    def on_stealth_gacha(self, pct):
        if self.controller.is_gacha_spinning:
            return

        bet_amount = round(self.data.churu * (pct / 100.0), 2)
        start_res = self.controller.handle_gacha_start(bet_amount)
        if start_res.get("status") != "started":
            self.label_payback_status.show_temp(
                text="▶ [이벤트] 영수증 금액 부족 (응모 불가)", fg="#A0A0A0", duration_ms=2000
            )
            return

        self.label_payback_status.show_temp(
            text="▶ [이벤트] 영수증 포인트 조회 중...", fg="#808080", duration_ms=None
        )

        confirmed_bet = start_res["bet"]
        confirmed_ratio = start_res["bet_ratio"]
        self.after(1500, lambda: self._finish_stealth_gacha(
            confirmed_bet, confirmed_ratio))

    def _finish_stealth_gacha(self, bet_amount, bet_ratio):
        res = self.controller.handle_gacha_finish(bet_amount, bet_ratio)
        if not res:
            return

        status = res["status"]
        pay_str = format_number(res.get("payout", 0))
        actual_pct = int(
            round((res.get("payout", 0) / res["bet"]) * 100)) if res["bet"] > 0 else 0

        if status == "jackpot":
            msg, color = f"▶ [당첨!] {actual_pct}% 페이백 (+{pay_str}원):", "#2E8B57"
        elif status == "win":
            msg, color = f"▶ [성공] {actual_pct}% 페이백 (+{pay_str}원):", "#2E8B57"
        elif status == "draw":
            msg, color = f"▶ [반환] 100% 원금 반환 ({pay_str}원):", "#4682B4"
        elif status == "lose":
            msg, color = f"▶ [미당첨] 25% 부분 환급 ({pay_str}원):", "#808080"
        elif status == "cursed":
            msg, color = "▶ [경고!] 멤버십 등급 보류 (위약금 발생):", "#DC143C"
        elif status == "bankrupt":
            msg, color = "▶ [소멸] 포인트 전액 만료 처리:", "#DC143C"
        elif status == "demoted":
            new_t = res.get("new_tier", 0)
            msg, color = f"▶ [강등!] 멤버십 {new_t}등급으로 영구 하락:", "#8B0000"
        else:
            msg, color = "▶ [이벤트] 페이백:", "#555555"

        self.label_payback_status.show_temp(
            text=msg, fg=color, duration_ms=3000)

    def on_stealth_bonus_gacha(self):
        if self.controller.is_gacha_spinning:
            return

        start_res = self.controller.handle_bonus_gacha_start()
        if start_res.get("status") != "started":
            return

        self.label_payback_status.show_temp(
            text="▶ [성과금] 특별 포인트 조회 중...", fg="#2E8B57", duration_ms=None
        )
        confirmed_bet = start_res["bet"]
        self.after(1500, lambda: self._finish_stealth_gacha(confirmed_bet, 0.0))

    def on_top_right_btn_click(self):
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
        self.label_hidden_churu.refresh()
        self._refresh_stealth_achievements()

        streak = self.data.stats.get("attendance_streak", 0)
        corp_cnt = self.data.get_total_corp_cards()
        corp_txt = f" | 법카 {corp_cnt}장(우클릭)" if corp_cnt > 0 else ""
        self.label_stealth_leave.config(
            text=f"● 근태: 연속 {streak}일 | 연차 {self.data.leave_tickets}/{MAX_LEAVE_TICKETS}일{corp_txt}"
        )

        bonus_cnt = self.data.get_total_bonus_gacha()
        if bonus_cnt > 0:
            self.btn_stealth_bonus_gacha.config(
                text=f"[성과금({bonus_cnt})]", state=tk.NORMAL, fg="#2E8B57", cursor="hand2"
            )
        else:
            self.btn_stealth_bonus_gacha.config(
                text="", state=tk.DISABLED, cursor=""
            )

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

        for key, cat in self.data.cats.items():
            btn = self.cat_buttons.get(key)
            if btn:
                display_name = self.cat_map.get(key, cat['name'])
                cost_1 = format_number(cat["cost"])
                cost_10 = format_number(cat["cost_ten"])
                mult, next_target = self.data.get_cat_milestone_info(
                    cat["count"])

                if next_target:
                    count_str = f"{cat['count']}/{next_target}개" + \
                        (f", x{mult}" if mult > 1 else "")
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

        for key, upg in self.data.upgrades.items():
            btn = self.upg_buttons.get(key)
            if btn:
                display_name = self.name_map.get(key, upg['name'])
                card_tag = " | 우:법카" if corp_cnt > 0 else ""
                if self.data.is_upgrade_maxed(key):
                    btn.config(
                        text=f"  [V] {display_name} (구매 완료 / MAX)", fg="#2E8B57", activeforeground="#2E8B57")
                elif self.data.churu >= upg["cost"]:
                    btn.config(
                        text=f"  [ ] {display_name} ({upg['level']}개) / {format_number(upg['cost'])}{card_tag}", fg="#000000", activeforeground="#000000")
                elif corp_cnt > 0:
                    btn.config(
                        text=f"  [C] {display_name} ({upg['level']}개) / 법인카드 가능{card_tag}", fg="#C71585", activeforeground="#C71585")
                else:
                    btn.config(
                        text=f"  [X] {display_name} ({upg['level']}개) / {format_number(upg['cost'])}", fg="#A0A0A0", activeforeground="#A0A0A0")

        if getattr(self.data, "pending_offline_reward", None):
            sec = self.data.pending_offline_reward["seconds"]
            hrs, mins = sec // 3600, (sec % 3600) // 60
            amt_str = format_number(self.data.pending_offline_reward["churu"])
            self.label_offline_notice.config(
                text=f"※ [임시 저장소] 미반영 백업 데이터 {amt_str}원 ({hrs}시간 {mins}분 누적) — [Esc] 전환 시 정산"
            )
            if not self.label_offline_notice.winfo_ismapped():
                self.label_offline_notice.pack(
                    fill=tk.X, after=self.label_hidden_churu.master)
        else:
            if self.label_offline_notice.winfo_ismapped():
                self.label_offline_notice.pack_forget()
