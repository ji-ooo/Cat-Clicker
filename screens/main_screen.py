# screens/main_screen.py
import time
import tkinter as tk
from cat_canvas import CatCanvas
from config import MAX_CHURU, MAX_LEAVE_TICKETS
from core.game_data import format_number
from core.mission_system import AGENT_RANKS
from screens.popups import ManualPopup
from screens.ui_helpers import ChuruHoverLabel


class MainGameScreen(tk.Frame):
    # ==========================================
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ==========================================
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.bg_color)
        self.controller = controller
        self.data = controller.data

        self.shop_buttons = {}
        self._manual_win = None
        self._tracked_popups = []  # 스텔스 전환 시 함께 닫을 팝업들 (소대 편성 창 등)

        self.create_widgets()

    def create_widgets(self):
        # --- [영역 1] 최상단 재화 · 생산력 · 환생 · 근태 정보 ---
        self.label_churu = ChuruHoverLabel(
            self, data=self.data,
            normal_fmt="🐾 츄르: {} 개", hover_fmt="{} 개",
            font=("Malgun Gothic", 20, "bold"),
            bg=self.controller.bg_color, fg="#D2691E",
        )
        self.label_churu.pack(pady=3)

        self.label_cps = tk.Label(
            self, text="", font=("Malgun Gothic", 11),
            bg=self.controller.bg_color, fg="#8B4513",
        )
        self.label_cps.pack()

        self.label_rebirth_info = tk.Label(
            self, text="", font=("Malgun Gothic", 10, "bold"),
            bg=self.controller.bg_color, fg="#9400D3",
        )
        self.label_rebirth_info.pack(pady=1)

        self.label_leave_info = tk.Label(
            self, text="", font=("Malgun Gothic", 9, "bold"),
            bg=self.controller.bg_color, fg="#2E8B57",
        )
        self.label_leave_info.pack(pady=(0, 1))

        # 모드 이동 버튼 + 화면 전환 연출 켜기/끄기 버튼을 한 줄에
        self.mode_row = tk.Frame(self, bg=self.controller.bg_color)
        self.btn_switch_mode = tk.Button(
            self.mode_row, text="🌙 말랑 비밀 아지트로 이동",
            font=("Malgun Gothic", 9, "bold"),
            bg="#2F4F4F", fg="#FFD700",
            activebackground="#1C3030", activeforeground="#FFD700",
            relief=tk.GROOVE, cursor="hand2",
            command=self.controller.handle_switch_mode,
        )
        self.btn_switch_mode.pack(side=tk.LEFT)
        self.btn_fx_toggle = tk.Button(
            self.mode_row, text="🎬 연출 ON", font=("Malgun Gothic", 8, "bold"),
            bg="#EDE7DA", fg="#5C3317", activebackground="#E0D8C8",
            relief=tk.GROOVE, cursor="hand2",
            command=self.controller.toggle_transition_fx,
        )
        self.btn_fx_toggle.pack(side=tk.LEFT, padx=(4, 0), fill=tk.Y)

        # --- [영역 2] 고양이 이름 & 기능 서브 메뉴 바 ---
        name_frame = tk.Frame(self, bg=self.controller.bg_color)
        name_frame.pack(pady=(2, 1))

        self.label_cat_name = tk.Label(
            name_frame, text="", font=("Malgun Gothic", 11, "bold"),
            bg=self.controller.bg_color, fg="#5C3317",
        )
        self.label_cat_name.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_rename = tk.Button(
            name_frame, text="✏ 이름 변경", font=("Malgun Gothic", 8, "bold"),
            bg="#FFE4C4", fg="#8B4513", relief=tk.GROOVE, cursor="hand2",
            command=self.controller.handle_rename_cat,
        )
        self.btn_rename.pack(side=tk.LEFT)

        self.btn_change_leader = tk.Button(
            name_frame, text="🔄 대표 교대", font=("Malgun Gothic", 8, "bold"),
            bg="#2D3748", fg="#FFD700", relief=tk.GROOVE, cursor="hand2",
            command=self.controller.handle_change_hard_leader,
        )

        self.sub_menu_frame = tk.Frame(self, bg=self.controller.bg_color)
        self.sub_menu_frame.pack(pady=(1, 2))
        sub_buttons = [
            ("btn_customize", "🎨 꾸미기", "#FFDAB9", "#8B4513",
             self.controller.show_customize_screen),
            ("btn_achievements", "🏆 업적", "#FFFACD", "#B8860B",
             self.controller.show_achievement_screen),
            ("btn_skills", "🌟 스킬", "#E6E6FA", "#4B0082",
             self.controller.show_skill_screen),
            ("btn_vault", "🔐 자물쇠", "#E0F2FE", "#0369A1",
             self.controller.show_vault_screen),
            ("btn_missions", "🌐 작전파견", "#2D3748", "#FFD700",
             self.controller.show_mission_screen),
            ("btn_manual", "📖 설명서", "#E0FFFF", "#008B8B", self.open_manual_popup),
        ]
        for attr, txt, bg_c, fg_c, cmd in sub_buttons:
            btn = tk.Button(
                self.sub_menu_frame, text=txt, font=(
                    "Malgun Gothic", 8, "bold"),
                bg=bg_c, fg=fg_c, relief=tk.GROOVE, cursor="hand2", command=cmd,
            )
            btn.pack(side=tk.LEFT, padx=2)
            setattr(self, attr, btn)

        # --- [영역 3] 중앙 고양이 캔버스 & 긴급 스텔스 안내 ---
        self.cat_canvas = CatCanvas(self, width=300, height=210)
        self.cat_canvas.pack(pady=3)
        self.cat_canvas.config(cursor="hand2")
        self.cat_canvas.bind("<Button-1>", self.controller.handle_cat_click)

        self.label_tip = tk.Label(
            self, text="🚨 사람 지나갈 때 [Spacebar]를 누르세요!",
            font=("Malgun Gothic", 9, "bold"),
            bg=self.controller.bg_color, fg="#FF0000",
        )
        self.label_tip.pack(pady=1)

        # --- [영역 4] 고양이 / 아지트 요원 영입 상점 ---
        shop_outer_frame = tk.LabelFrame(
            self, text="🛒 고양이 영입 상점 🛒",
            font=("Malgun Gothic", 10, "bold"),
            bg=self.controller.bg_color, fg="#8B4513", padx=15, pady=5
        )
        shop_outer_frame.pack(fill=tk.X, padx=25, pady=3)

        for key in self.data.cats.keys():
            btn = tk.Button(
                shop_outer_frame, text="", font=("Malgun Gothic", 9),
                height=2, bg="#FFFFFF", bd=2, relief=tk.GROOVE,
                command=lambda k=key: self.controller.handle_buy(k),
            )
            btn.pack(fill=tk.X, pady=2)
            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_buy_ten(k))
            self.shop_buttons[key] = btn

        # --- [영역 5] 하단 환생 & 보조 화면 이동 버튼 바 ---
        ctrl_frame = tk.Frame(self, bg=self.controller.bg_color)
        ctrl_frame.pack(fill=tk.X, padx=25, pady=3)

        self.btn_rebirth = tk.Button(
            ctrl_frame, text="🔮 고양이 천국으로 환생하기",
            font=("Malgun Gothic", 10, "bold"),
            bg="#8A2BE2", fg="#FFFFFF", activebackground="#4B0082",
            height=1, command=self.controller.handle_rebirth,
        )
        self.btn_rebirth.pack(fill=tk.X, pady=1)

        sub_ctrl_frame = tk.Frame(ctrl_frame, bg=self.controller.bg_color)
        sub_ctrl_frame.pack(fill=tk.X, pady=1)

        self.btn_go_upgrade = tk.Button(
            sub_ctrl_frame, text="🏪 업그레이드", font=("Malgun Gothic", 9, "bold"),
            bg="#FFA500", fg="#FFFFFF", activebackground="#FF8C00", height=1,
            command=self.controller.show_upgrade_screen,
        )
        self.btn_go_upgrade.pack(
            side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

        self.btn_go_gacha = tk.Button(
            sub_ctrl_frame, text="🎰 츄르 가챠", font=("Malgun Gothic", 9, "bold"),
            bg="#FF1493", fg="#FFFFFF", activebackground="#C71585", height=1,
            command=self.controller.show_gacha_screen,
        )
        self.btn_go_gacha.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

        self.btn_go_backup = tk.Button(
            sub_ctrl_frame, text="🕒 백업", font=("Malgun Gothic", 9, "bold"),
            bg="#4682B4", fg="#FFFFFF", activebackground="#2B547E", height=1,
            command=self.controller.show_backup_screen,
        )
        self.btn_go_backup.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

        self.btn_reset = tk.Button(
            sub_ctrl_frame, text="초기화", font=("Malgun Gothic", 9),
            bg="#FFB6C1", fg="#FF0000", activebackground="#FF69B4", height=1,
            command=self.controller.handle_reset,
        )
        self.btn_reset.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

    # ==========================================
    # 2. 설명서 팝업 제어
    # ==========================================
    def open_manual_popup(self):
        if self._manual_win and self._manual_win.winfo_exists():
            self._manual_win.lift()
            return
        self._manual_win = ManualPopup(self, self.controller)

    def track_popup(self, win):
        """스텔스 전환 때 같이 닫히도록 팝업을 등록"""
        self._tracked_popups = [w for w in self._tracked_popups if w.winfo_exists()]
        self._tracked_popups.append(win)

    def close_all_popups(self):
        if self._manual_win and self._manual_win.winfo_exists():
            self._manual_win.destroy()
        for win in self._tracked_popups:
            if win.winfo_exists():
                win.destroy()
        self._tracked_popups = []

    # ==========================================
    # 3. UI 실시간 갱신 & 모드 테마 동기화
    # ==========================================
    def _cfg(self, widget, **kw):
        """값이 실제로 바뀐 옵션만 위젯에 설정한다 (매 틱 같은 값을 다시 넣지 않도록)."""
        changed = {k: v for k, v in kw.items() if str(widget.cget(k)) != str(v)}
        if changed:
            widget.config(**changed)

    def update_ui(self):
        is_hard = (self.data.active_mode == "hard")
        self._apply_mode_theme(is_hard)

        if len(self.data.graduates) > 0:
            self._cfg(self.btn_switch_mode,
                text="🏠 집(노말 모드)으로 돌아가기" if is_hard else "🌙 말랑 비밀 아지트로 이동",
                bg="#4A5568" if is_hard else "#2F4F4F",
                fg="#FFFFFF" if is_hard else "#FFD700",
            )
            fx_on = self.data.transition_fx_enabled
            self._cfg(self.btn_fx_toggle, text="🎬 연출 ON" if fx_on else "🎬 연출 OFF",
                      fg=("#F0F4F8" if is_hard else "#5C3317") if fx_on else ("#718096" if is_hard else "#999999"))
            if not self.mode_row.winfo_ismapped():
                self.mode_row.pack(
                    pady=(2, 2), after=self.label_leave_info)
        elif self.mode_row.winfo_ismapped():
            self.mode_row.pack_forget()

        if is_hard and len(self.data.graduates) > 0:
            leader = self.data.get_hard_leader()
            if leader:
                self.data.modes["hard"].cat_name = leader["name"]
            if not self.btn_change_leader.winfo_ismapped():
                self.btn_change_leader.pack(side=tk.LEFT, padx=(4, 0))
        elif self.btn_change_leader.winfo_ismapped():
            self.btn_change_leader.pack_forget()

        v_keys = getattr(self.data, "vault_keys", 0)
        if not self.btn_vault.winfo_ismapped():
            self.btn_vault.pack(side=tk.LEFT, padx=2, before=self.btn_manual)
        self._cfg(self.btn_vault,
            text=f"🔐 자물쇠({v_keys})" if (
                v_keys > 0 or self.data.vault_session) else "🔐 자물쇠"
        )

        if len(self.data.graduates) > 0:
            if not self.btn_missions.winfo_ismapped():
                self.btn_missions.pack(
                    side=tk.LEFT, padx=2, before=self.btn_manual)
            has_done = any(time.time() >= m["end_time"]
                           for m in self.data.active_missions)
            if has_done:
                self._cfg(self.btn_missions,
                    text="🎁 작전완료!", bg="#38A169", fg="#FFFFFF")
            else:
                cnt = len(self.data.active_missions)
                self._cfg(self.btn_missions,
                    text=f"🌐 작전({cnt}/2)" if cnt > 0 else "🌐 작전파견", bg="#2D3748", fg="#FFD700"
                )
        elif self.btn_missions.winfo_ismapped():
            self.btn_missions.pack_forget()

        mode_tag = "🌙 [아지트] " if is_hard else "🏷 "
        self._cfg(self.label_cat_name, text=f"{mode_tag}{self.data.cat_name}")
        self.label_churu.refresh()
        if self.data.churu >= self.data.get_max_churu():
            self._cfg(self.label_churu, text=f"🐾 츄르: {format_number(self.data.get_max_churu())} 개 (MAX)")
        self._cfg(self.label_cps,
            text=f"⚡ 최종 생산: {format_number(self.data.cps)}/초 | 👆 클릭당: +{format_number(self.data.click_power)}"
        )

        bonus_pct = int(self.data.total_rebirth_bonus * 100)
        if self.data.is_cursed:
            eff_tier = self.data.get_effective_rebirth_tier()
            self._cfg(self.label_rebirth_info,
                text=f"⚠️ 저주 적용: {eff_tier}단계 효과 (원래 {self.data.rebirth_tier}단계 | 보너스: +{bonus_pct}%)",
                fg="#DC143C"
            )
        else:
            self._cfg(self.label_rebirth_info,
                text=f"현재 환생: {self.data.rebirth_tier}단계 (영구 생산력 보너스: +{bonus_pct}%)",
                fg="#9400D3"
            )

        streak = self.data.stats.get("attendance_streak", 0)
        self._cfg(self.label_leave_info,
            text=f"📅 연속 출석: {streak}일 | 🏖️ 출석 보호권: {self.data.leave_tickets}/{MAX_LEAVE_TICKETS}장"
        )

        sp = self.data.skill_points
        self._cfg(self.btn_skills,
            text=f"🌟 스킬({sp})" if sp > 0 else "🌟 스킬",
            bg="#DDA0DD" if sp > 0 else "#E6E6FA", fg="#4B0082"
        )

        if self.data.can_graduate_normal():
            self._cfg(self.btn_rebirth,
                text="🔮 고양이 천국으로 환생하기", state=tk.NORMAL, bg="#8A2BE2")
        else:
            can_rebirth, milestone = self.data.check_next_rebirth_milestone()
            if can_rebirth == "cursed":
                self._cfg(self.btn_rebirth,
                    text=f"⚠️ 저주 상태! 가챠 화면에서 보석금({format_number(self.data.get_bail_cost())}) 납부 필요",
                    state=tk.DISABLED, bg="#DC143C"
                )
            elif can_rebirth == "max_tier":
                self._cfg(self.btn_rebirth,
                    text="🔮 최고 단계 환생 완료 (전설의 집사)", state=tk.DISABLED, bg="#555555")
            elif can_rebirth:
                self._cfg(self.btn_rebirth,
                    text=f"🔮 환생 가능! ({format_number(milestone['req_churu'])} 츄르 달성)", state=tk.NORMAL, bg="#8A2BE2"
                )
            else:
                self._cfg(self.btn_rebirth,
                    text=f"🔒 환생 잠김 ({format_number(milestone['req_churu'])} 츄르 필요)", state=tk.DISABLED, bg="#A9A9A9"
                )

        for idx, (key, cat) in enumerate(self.data.cats.items()):
            if key not in self.shop_buttons:
                continue
            if is_hard and idx >= len(self.data.graduates):
                rank_info = AGENT_RANKS[idx]
                self._cfg(self.shop_buttons[key],
                    text=f"🔒 [{rank_info['rank_name']} 공석]\n노말 모드 {rank_info['req_graduates']}회 졸업 시 요원 슬롯 해금!",
                    fg="#888888", activeforeground="#888888", bg="#EAEAEA", state=tk.DISABLED
                )
                continue

            cost_1 = format_number(cat["cost"])
            cost_10 = format_number(cat.get("cost_ten", cat["cost"]))
            mult, next_target = self.data.get_cat_milestone_info(cat["count"])
            real_cps = self.data.get_cat_real_unit_cps(key)
            target_txt = f"🎯{next_target}" if next_target else "👑MAX"
            mult_txt = f" | 🔥x{mult}" if mult > 1 else ""

            if is_hard:
                deployed_ag = self.data.get_agent_by_id(
                    self.data.deployed_slots.get(key))
                short_rank = ["수습", "정예", "대장"][idx]
                if not deployed_ag:
                    self._cfg(self.shop_buttons[key],
                        text=f"[{short_rank}] (요원 미배치 · 휴업) Lv.{cat['count']}\n작전 > 요원 탭에서 요원을 배치하면 다시 가동돼요",
                        fg="#888888", activeforeground="#888888", bg="#F2F2F2", state=tk.NORMAL
                    )
                    continue
                on_mission = self.data.get_agent_status(deployed_ag["id"])[0] == "mission"
                ag_label = f"{deployed_ag['name']} (파견 중 · 생산↓)" if on_mission else deployed_ag["name"]
                text_layout = (
                    f"[{short_rank}] {ag_label} Lv.{cat['count']} [+{format_number(real_cps)}/초{mult_txt}]\n"
                    f"{target_txt}Lv | 💰1Lv {cost_1} | 💰10Lv(우) {cost_10}"
                )
            else:
                text_layout = (
                    f"{cat['name']} ({cat['count']}마리) [+{format_number(real_cps)}/초{mult_txt}]\n"
                    f"{target_txt}마리 | 💰1마리 {cost_1} | 💰10마리(우) {cost_10}"
                )
            fg_color = "#000000" if self.data.churu >= cat["cost"] else "#A0A0A0"
            self._cfg(self.shop_buttons[key],
                text=text_layout, fg=fg_color, activeforeground=fg_color, bg="#FFFFFF", state=tk.NORMAL
            )

    def _apply_mode_theme(self, is_hard):
        bg = "#1E222D" if is_hard else self.controller.bg_color
        canvas_bg = "#141824" if is_hard else "#FFF8DC"
        fg_main = "#F0F4F8" if is_hard else "#5C3317"
        fg_sub = "#A0AEC0" if is_hard else "#8B4513"

        if self.cget("bg") == bg:
            return

        self.configure(bg=bg)
        self.cat_canvas.configure(bg=canvas_bg)
        self.label_churu.configure(
            bg=bg, fg="#FFD700" if is_hard else "#D2691E")
        self.label_cps.configure(bg=bg, fg=fg_sub)
        self.label_rebirth_info.configure(
            bg=bg, fg="#63B3ED" if is_hard else "#9400D3")
        self.label_leave_info.configure(
            bg=bg, fg="#68D391" if is_hard else "#2E8B57")
        self.label_tip.configure(bg=bg, fg="#FC8181" if is_hard else "#FF0000")

        self.label_cat_name.master.configure(bg=bg)
        self.mode_row.configure(bg=bg)  # 이동 버튼과 연출 버튼 사이 빈칸도 테마 색으로
        self.btn_fx_toggle.configure(
            bg="#2D3748" if is_hard else "#EDE7DA",
            activebackground="#4A5568" if is_hard else "#E0D8C8")
        self.sub_menu_frame.configure(bg=bg)
        self.label_cat_name.configure(bg=bg, fg=fg_main)
        self.btn_rebirth.master.configure(bg=bg)
        for child in self.btn_rebirth.master.winfo_children():
            if isinstance(child, tk.Frame):
                child.configure(bg=bg)
        for btn in self.shop_buttons.values():
            btn.master.configure(bg=bg, fg="#FFD700" if is_hard else "#8B4513")
