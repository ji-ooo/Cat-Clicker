# screens/stealth_screen.py
import json
import os
import time
import tkinter as tk
from config import (
    ACHIEVEMENTS, MAX_LEAVE_TICKETS, REBIRTH_SKILL_TREE, SKILL_NODE_MAP, format_skill_value,
    format_achievement_reward,
)
from core.game_data import format_number
from screens.ui_helpers import AutoResetLabel, ChuruHoverLabel
from secret_codes import execute_secret_code
from core.mission_system import MAX_CONCURRENT_MISSIONS
from core.vault_system import VAULT_TIERS



class _TextPeer(tk.Text):
    """다른 Text와 내용(글자·되돌리기)을 공유하는 Text (Tk의 text peer 기능).
    한쪽에 쓰면 다른 쪽에도 바로 보이고, 커서·스크롤 위치만 따로 움직임."""

    def __init__(self, master, main_text, **kw):
        tk.BaseWidget._setup(self, master, {})
        main_text.tk.call(main_text._w, "peer", "create", self._w)
        if kw:
            self.config(**kw)

class StealthScreen(tk.Frame):
    """보안 모드 (노션 토글 스타일 장보기 & 업무 메모 위장) 화면 컴포넌트"""

    # ==========================================
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ==========================================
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

        # 메모장 탭: 누를 게 많은 업그레이드·스킬은 별도 탭(파일)으로 분리
        self.TABS = [
            ("memo", "메모.txt"),
            ("shop", "장보기.txt"),
            ("upg", "다이소.txt"),
            ("work", "업무.txt"),
        ]
        self.skill_branch_map = {
            "system": "■ 운영·관리 역량",
            "active": "■ 현장 대응 역량",
            "gacha": "■ 리스크 관리 역량",
        }
        # 역량평가표에서 보일 위장 항목명 (실제 스킬명 대신 업무 용어)
        self.skill_alias = {
            "sy_vault_bonus": "출장비 정산",
            "sy_fast_dispatch": "물류 효율화",
            "sy_relic_lab": "연구개발 투자",
            "st_overdrive": "성과 연동 인센티브",
            "ac_power": "타이핑 속도",
            "ac_discount": "거래처 단가 협상",
            "ac_cps_link": "회의 시간 관리",
            "ac_crit": "몰입 근무",
            "ga_payout": "투자 수익률 관리",
            "ga_shield": "손실 위험 관리",
            "ga_offline_cap": "재고 창고 관리",
            "ga_daily_boost": "우수 협력사 계약",
        }
        self.current_tab = "memo"
        self.tab_buttons = {}
        self.pages = {}
        self.skill_buttons = {}

        self.is_rebirth_hovered = False
        self.toggles = {"cat": False, "ach": False, "upg": False, "ship": False,
                        "skill": False, "vault": False}
        # 보안 점검(자물쇠 게임) 상태
        self._vault_snapshot = None
        self._vault_abort_armed = False
        self.vault_entry = None
        # 택배 배송 조회(비밀 작전) 상태
        self._ship_pick_board = None      # 발송 신청 중인 의뢰 board_id
        self._ship_pick_agents = []       # 선택한 담당자(요원) id
        self._ship_snapshot = None
        self._ship_timer_labels = []
        self._last_ach_snapshot = None

        self._last_type_time = 0.0
        self._memo_path = os.path.join(
            self.data.base_path, "memo.json")
        self._memo_save_after_id = None

        self.create_widgets()

    def create_widgets(self):
        # --- [영역 0] 메모장 스타일 파일 탭 바 ---
        tab_bar = tk.Frame(self, bg="#F3F3F3")
        tab_bar.pack(fill=tk.X)
        self.tab_bar = tab_bar
        for key, title in self.TABS:
            btn = tk.Button(
                tab_bar, text=f" {title} ", font=("Malgun Gothic", 9),
                bd=0, highlightthickness=0, padx=10, pady=3, cursor="hand2",
                command=lambda k=key: self.select_tab(k)
            )
            btn.pack(side=tk.LEFT, padx=(4 if key == "memo" else 0, 1), pady=(4, 0))
            self.tab_buttons[key] = btn

        # --- [상단 공용 1] 정산 잔액(츄르) & 멤버십 등급(환생/졸업/위약금) ---
        top_frame = tk.Frame(self, bg="#FFFFFF")
        top_frame.pack(fill=tk.X, padx=15, pady=(5, 2))

        self.label_offline_notice = tk.Label(
            self, text="", font=("Malgun Gothic", 8, "bold"),
            bg="#FFFDF0", fg="#B8860B", anchor="w", padx=15, pady=2
        )

        self.label_hidden_churu = ChuruHoverLabel(
            top_frame, data=self.data,
            normal_fmt="● 정산 잔액: {} 원", hover_fmt="{} 원",
            font=("Malgun Gothic", 9), bg="#FFFFFF", fg="#666666",
            width=36, anchor="w", justify=tk.LEFT
        )
        self.label_hidden_churu.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.btn_hidden_rebirth = tk.Button(
            top_frame, text="", font=("Malgun Gothic", 9),
            bg="#FFFFFF", activebackground="#FFFFFF",
            bd=0, highlightthickness=0, width=26, justify=tk.RIGHT,
            command=self.on_top_right_btn_click
        )
        self.btn_hidden_rebirth.pack(side=tk.RIGHT, padx=2)
        self.btn_hidden_rebirth.bind("<Enter>", self.on_rebirth_enter)
        self.btn_hidden_rebirth.bind("<Leave>", self.on_rebirth_leave)

        # --- [상단 공용 2] 페이백(가챠) & 장부 전환(노말/하드) ---
        payback_frame = tk.Frame(self, bg="#FFFFFF")
        payback_frame.pack(fill=tk.X, padx=15, pady=(0, 2))

        self.label_payback_status = AutoResetLabel(
            payback_frame, default_text="▶ [이벤트] 페이백:",
            default_fg="#555555", default_bg="#FFFFFF",
            font=("Malgun Gothic", 9), anchor="w"
        )
        self.label_payback_status.pack(side=tk.LEFT)

        for pct in (10, 35, 70, 100):
            tk.Button(
                payback_frame, text=f"[{pct}%]", font=("Malgun Gothic", 9, "bold"),
                bg="#FFFFFF", activebackground="#F0F0F0",
                fg="#FF8C00" if pct >= 35 else "#4682B4",
                bd=0, highlightthickness=0, cursor="hand2",
                command=lambda p=pct: self.on_stealth_gacha(p)
            ).pack(side=tk.LEFT, padx=1)

        self.btn_stealth_bonus_gacha = tk.Button(
            payback_frame, text="", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F0F0F0", fg="#2E8B57",
            bd=0, highlightthickness=0, cursor="hand2",
            command=self.on_stealth_bonus_gacha
        )
        self.btn_stealth_bonus_gacha.pack(side=tk.LEFT, padx=2)

        self.btn_stealth_manual = tk.Button(
            payback_frame, text="[?]", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F0F0F0", fg="#888888",
            bd=0, highlightthickness=0, cursor="hand2",
            command=self.controller.main_screen.open_manual_popup
        )
        self.btn_stealth_manual.pack(side=tk.RIGHT, padx=(2, 0))

        # 장부 전환 = 집(노말) <-> 비밀 아지트(하드). 졸업 요원이 있을 때만 보임
        self.btn_stealth_ledger = tk.Button(
            self.tab_bar, text="", font=("Malgun Gothic", 9, "bold"),
            bg="#F3F3F3", activebackground="#E8E8E8", fg="#5B6B7A",
            bd=0, highlightthickness=0, cursor="hand2",
            command=self.on_stealth_ledger_toggle
        )

        # --- 탭 본문 페이지 ---
        tk.Frame(self, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=(3, 0))
        body = tk.Frame(self, bg="#FFFFFF")
        body.pack(fill=tk.BOTH, expand=True)
        self.pages = {key: tk.Frame(body, bg="#FFFFFF") for key, _ in self.TABS}
        memo_page = self.pages["memo"]
        shop_page = self.pages["shop"]
        upg_page = self.pages["upg"]
        skill_page = self.pages["work"]

        def page_title(page, text, fg):
            tk.Label(
                page, text=text, font=("Malgun Gothic", 9, "bold"),
                bg="#FFFFFF", fg=fg, anchor="w"
            ).pack(fill=tk.X, padx=15, pady=(6, 4))

        # --- [탭] 업무메모: 메모장 본문만 ---
        self.fake_text = tk.Text(
            memo_page, font=("Malgun Gothic", 10), bd=0, highlightthickness=0,
            wrap=tk.WORD, padx=15, pady=5
        )
        self.fake_text.pack(fill=tk.BOTH, expand=True)
        self.load_memo()

        self.fake_text.bind("<KeyPress>", self._on_fake_text_key)
        self.fake_text.bind("<KeyRelease>", self._schedule_memo_save)
        self.fake_text.bind("<Return>", self._on_fake_text_return)

        # --- [탭] 장보기목록: 토글 1 이마트 장보기(고양이 영입) + 토글 2 스탬프 미션(근태·업적) ---
        cat_zone = tk.Frame(shop_page, bg="#FFFFFF")
        cat_zone.pack(fill=tk.X, padx=15, pady=(6, 1))
        self.btn_toggle_cat = tk.Button(
            cat_zone, text="▶ 이마트 장보기 목록", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F8F8F8", fg="#FF8C00",
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
            command=lambda: self.toggle_section("cat")
        )
        self.btn_toggle_cat.pack(fill=tk.X)
        self.cat_content = tk.Frame(cat_zone, bg="#FFFFFF")
        for key, cat in self.data.cats.items():
            btn = tk.Button(
                self.cat_content, text=f"  [ ] {self.cat_map.get(key, cat['name'])} / {cat['cost']}",
                font=("Malgun Gothic", 9), bg="#FFFFFF", activebackground="#FFFFFF",
                fg="#000000", bd=0, highlightthickness=0, anchor="w", cursor="hand2",
                command=lambda k=key: self.controller.handle_buy(k)
            )
            btn.pack(fill=tk.X, pady=1)
            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_buy_ten(k))
            self.cat_buttons[key] = btn

        tk.Frame(shop_page, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=3)
        ach_zone = tk.Frame(shop_page, bg="#FFFFFF")
        ach_zone.pack(fill=tk.X, padx=15, pady=1)
        self.btn_toggle_ach = tk.Button(
            ach_zone, text="▶ 영수증 스탬프 미션", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F8F8F8", fg="#2E8B57",
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
            command=lambda: self.toggle_section("ach")
        )
        self.btn_toggle_ach.pack(fill=tk.X)
        self.ach_content = tk.Frame(ach_zone, bg="#FFFFFF")
        self.label_stealth_leave = tk.Label(
            self.ach_content, text="", font=("Malgun Gothic", 9),
            bg="#FFFFFF", fg="#666666", anchor="w"
        )
        self.label_stealth_leave.pack(fill=tk.X, pady=(2, 2))
        self.ach_text = tk.Text(
            self.ach_content, font=("Malgun Gothic", 8), bg="#FAFAFA", fg="#444444",
            bd=0, highlightthickness=0, wrap=tk.WORD, height=9, padx=8, pady=4, cursor="arrow"
        )
        self.ach_text.pack(fill=tk.X, pady=(2, 4))
        self.ach_text.config(state=tk.DISABLED)

        # --- [탭] 다이소 구매목록: 업그레이드 + 법카 정보 ---
        upg_zone = tk.Frame(upg_page, bg="#FFFFFF")
        upg_zone.pack(fill=tk.X, padx=15, pady=(6, 1))
        self.btn_toggle_upg = tk.Button(
            upg_zone, text="▶ 다이소 구매 목록", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F8F8F8", fg="#DC143C",
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
            command=lambda: self.toggle_section("upg")
        )
        self.btn_toggle_upg.pack(fill=tk.X)
        self.upg_content = tk.Frame(upg_zone, bg="#FFFFFF")
        upg_content = self.upg_content
        self.label_stealth_corp = tk.Label(
            upg_content, text="", font=("Malgun Gothic", 9),
            bg="#FFFFFF", fg="#666666", anchor="w"
        )
        self.label_stealth_corp.pack(fill=tk.X, pady=(2, 4))
        for key, upg in self.data.upgrades.items():
            btn = tk.Button(
                upg_content, text=f"  [ ] {self.name_map.get(key, upg['name'])} / {upg['cost']}",
                font=("Malgun Gothic", 9), bg="#FFFFFF", activebackground="#FFFFFF",
                fg="#000000", bd=0, highlightthickness=0, anchor="w", cursor="hand2",
                command=lambda k=key: self.controller.handle_upgrade_buy(k)
            )
            btn.pack(fill=tk.X, pady=1)
            btn.bind("<Button-3>", lambda event,
                     k=key: self.controller.handle_upgrade_corp_card(k))
            self.upg_buttons[key] = btn

        # --- 다이소 탭 토글: 택배 배송 조회 (= 비밀 작전 파견/상태/수령) ---
        self.ship_sep = tk.Frame(upg_page, height=1, bg="#E0E0E0")
        self.ship_zone = tk.Frame(upg_page, bg="#FFFFFF")
        self.btn_toggle_ship = tk.Button(
            self.ship_zone, text="▶ 택배 배송 조회", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F8F8F8", fg="#5B6B7A",
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
            command=lambda: self.toggle_section("ship")
        )
        self.btn_toggle_ship.pack(fill=tk.X)
        self.ship_content = tk.Frame(self.ship_zone, bg="#FFFFFF")
        self.label_ship_status = AutoResetLabel(
            self.ship_content, default_text="", default_fg="#888888", default_bg="#FFFFFF",
            font=("Malgun Gothic", 8), anchor="w"
        )
        self.ship_rows = tk.Frame(self.ship_content, bg="#FFFFFF")
        self.ship_rows.pack(fill=tk.X)
        self.label_ship_status.pack(fill=tk.X, pady=(2, 0))

        # --- [탭] 업무: 토글 1 역량평가표(스킬) + 토글 2 보안 점검(자물쇠 게임) ---
        skill_zone = tk.Frame(skill_page, bg="#FFFFFF")
        skill_zone.pack(fill=tk.X, padx=15, pady=(6, 1))
        self.btn_toggle_skill = tk.Button(
            skill_zone, text="▶ 역량평가표", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F8F8F8", fg="#4682B4",
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
            command=lambda: self.toggle_section("skill")
        )
        self.btn_toggle_skill.pack(fill=tk.X)
        self.skill_content = tk.Frame(skill_zone, bg="#FFFFFF")
        sc = self.skill_content
        self.label_skill_points = tk.Label(
            sc, text="", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", fg="#4682B4", anchor="w"
        )
        self.label_skill_points.pack(fill=tk.X, pady=(2, 2))
        self.label_skill_status = AutoResetLabel(
            sc, default_text="※ 항목별 평가 등급 입력란",
            default_fg="#888888", default_bg="#FFFFFF",
            font=("Malgun Gothic", 8), anchor="w"
        )
        self.label_skill_status.pack(fill=tk.X, pady=(0, 4))
        for branch_key, branch in REBIRTH_SKILL_TREE.items():
            tk.Label(
                sc, text=self.skill_branch_map.get(branch_key, branch["title"]),
                font=("Malgun Gothic", 9, "bold"), bg="#FFFFFF", fg="#333333", anchor="w"
            ).pack(fill=tk.X, pady=(4, 0))
            for sk in branch["skills"]:
                btn = tk.Button(
                    sc, text="", font=("Malgun Gothic", 9),
                    bg="#FFFFFF", activebackground="#FFFFFF", fg="#000000",
                    bd=0, highlightthickness=0, anchor="w", cursor="hand2",
                    command=lambda sid=sk["id"]: self.on_stealth_skill_click(sid)
                )
                btn.pack(fill=tk.X, pady=0)
                btn.bind("<Enter>", lambda e, sid=sk["id"]: self.label_skill_status.show_temp(
                    text=self._skill_hover_text(sid), fg="#555555", duration_ms=4000))
                self.skill_buttons[sk["id"]] = btn

        tk.Frame(skill_page, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=3)
        vault_zone = tk.Frame(skill_page, bg="#FFFFFF")
        vault_zone.pack(fill=tk.X, padx=15, pady=1)
        self.btn_toggle_vault = tk.Button(
            vault_zone, text="▶ 보안 점검", font=("Malgun Gothic", 9, "bold"),
            bg="#FFFFFF", activebackground="#F8F8F8", fg="#8B4513",
            bd=0, highlightthickness=0, anchor="w", cursor="hand2",
            command=lambda: self.toggle_section("vault")
        )
        self.btn_toggle_vault.pack(fill=tk.X)
        self.vault_content = tk.Frame(vault_zone, bg="#FFFFFF")
        self.vault_rows = tk.Frame(self.vault_content, bg="#FFFFFF")
        self.vault_rows.pack(fill=tk.X)
        self.label_vault_status = AutoResetLabel(
            self.vault_content, default_text="", default_fg="#888888", default_bg="#FFFFFF",
            font=("Malgun Gothic", 8), anchor="w"
        )
        self.label_vault_status.pack(fill=tk.X, pady=(2, 0))

        # 보안 점검 아래 메모: 업무메모 탭과 같은 내용 (한쪽에 쓰면 다른 쪽에도 바로 보임)
        self.vault_memo_zone = tk.Frame(skill_page, bg="#FFFFFF")
        tk.Frame(self.vault_memo_zone, height=1, bg="#E0E0E0").pack(fill=tk.X, pady=(3, 2))
        tk.Label(self.vault_memo_zone, text="업무메모", font=("Malgun Gothic", 8),
                 bg="#FFFFFF", fg="#888888", anchor="w").pack(fill=tk.X, padx=15)
        self.vault_memo = _TextPeer(
            self.vault_memo_zone, self.fake_text, font=("Malgun Gothic", 10), bd=0,
            highlightthickness=0, wrap=tk.WORD, padx=15, pady=3, height=6)
        self.vault_memo.pack(fill=tk.BOTH, expand=True)
        self.vault_memo.bind("<KeyPress>", self._on_fake_text_key)
        self.vault_memo.bind("<KeyRelease>", self._schedule_memo_save)

        self.select_tab("memo", refresh=False)

    # ------------------------------------------
    # 메모장 탭 전환 & 역량평가표(스킬)
    # ------------------------------------------
    def select_tab(self, key, refresh=True):
        if key not in self.pages:
            return
        self.current_tab = key
        for k, page in self.pages.items():
            if k == key:
                page.pack(fill=tk.BOTH, expand=True)
            else:
                page.pack_forget()
        for k, btn in self.tab_buttons.items():
            active = (k == key)
            btn.config(
                bg="#FFFFFF" if active else "#F3F3F3",
                activebackground="#FFFFFF" if active else "#E8E8E8",
                fg="#000000" if active else "#777777",
                font=("Malgun Gothic", 9, "bold" if active else "normal"),
            )
        if key == "memo":
            self.fake_text.focus_set()
        if refresh:
            if key == "shop" and self.toggles["ach"]:
                self._refresh_stealth_achievements(force=True)
            if key == "upg" and self.toggles["ship"]:
                self._rebuild_ship(force=True)
            if key == "work" and self.toggles["vault"]:
                self._rebuild_vault(force=True)
            self.update_ui()

    def on_stealth_ledger_toggle(self):
        if self.data.switch_mode():
            self.controller.main_screen.cat_canvas.customize(**self.data.cat_style)
            self.update_ui()

    def on_stealth_skill_click(self, skill_id):
        res = self.data.upgrade_skill(skill_id)
        msgs = {
            "success": ("※ 평가 점수 배정 완료.", "#2E8B57"),
            "max_lv": ("※ 이미 최고 등급인 항목입니다.", "#888888"),
            "req_locked": ("※ 선행 항목 등급이 부족합니다.", "#B8860B"),
            "no_sp": ("※ 배정 가능한 평가 점수가 부족합니다.", "#DC143C"),
        }
        text, fg = msgs.get(res, ("※ 처리할 수 없는 항목입니다.", "#888888"))
        self.label_skill_status.show_temp(text=text, fg=fg, duration_ms=2500)
        self.update_ui()

    def _skill_hover_text(self, sid):
        sk = SKILL_NODE_MAP[sid]
        lv = self.data.get_skill_level(sid)
        cur = format_skill_value(sk, self.data.get_skill_effect(sid)) if lv > 0 else "없음"
        if lv < sk["max_lv"]:
            nxt = format_skill_value(sk, self.data.get_skill_effect(sid, lv + 1))
            return f"※ {sk['desc']} | 현재 {cur} → 다음 {nxt}"
        return f"※ {sk['desc']} | 현재 {cur} (최대)"

    def _refresh_skill_tab(self):
        self.label_skill_points.config(
            text=f"역량평가표  |  잔여 평가 점수: {self.data.skill_points}점"
        )
        for sid, btn in self.skill_buttons.items():
            sk = SKILL_NODE_MAP[sid]
            name = self.skill_alias.get(sid, sk["name"])
            lv, max_lv = self.data.get_skill_level(sid), sk["max_lv"]
            if lv >= max_lv:
                btn.config(text=f"  [V] {name} ({lv}/{max_lv}) 완료",
                           fg="#2E8B57", activeforeground="#2E8B57")
                continue
            ok, reason = self.data.can_upgrade_skill(sid)
            if reason == "req_locked":
                req_id, req_lv = sk["req"]
                req_name = self.skill_alias.get(req_id, SKILL_NODE_MAP[req_id]["name"])
                btn.config(text=f"  [-] {name} ({lv}/{max_lv}) - 선행: {req_name} {req_lv}등급",
                           fg="#C0C0C0", activeforeground="#C0C0C0")
            else:
                mark = " " if ok else "X"
                btn.config(text=f"  [{mark}] {name} ({lv}/{max_lv}) / {self.data.get_skill_next_cost(sid)}점",
                           fg="#000000" if ok else "#A0A0A0",
                           activeforeground="#000000" if ok else "#A0A0A0")

    def load_memo(self):
        default_text = "# TODO\n## 지난 주 금요일 메일 취합 회신 (중요 메일함)\n## "
        content = default_text
        if os.path.exists(self._memo_path):
            try:
                with open(self._memo_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and "content" in data:
                    content = data["content"]
            except Exception as e:
                print(f"메모 불러오기 실패: {e}")

        self.fake_text.delete("1.0", tk.END)
        self.fake_text.insert("1.0", content)

    def _schedule_memo_save(self, event=None):
        if self._memo_save_after_id is not None:
            try:
                self.after_cancel(self._memo_save_after_id)
            except Exception:
                pass
        self._memo_save_after_id = self.after(1500, self.save_memo_now)

    def save_memo_now(self):
        if self._memo_save_after_id is not None:
            try:
                self.after_cancel(self._memo_save_after_id)
            except Exception:
                pass
            self._memo_save_after_id = None

        try:
            content = self.fake_text.get("1.0", "end-1c")
            with open(self._memo_path, "w", encoding="utf-8") as f:
                json.dump(
                    {"content": content, "updated_at": time.time()},
                    f, ensure_ascii=False, indent=2
                )
        except Exception as e:
            print(f"메모 저장 실패: {e}")

    def _on_fake_text_key(self, event):
        if event.keysym in (
            "Escape", "Shift_L", "Shift_R", "Control_L", "Control_R",
            "Alt_L", "Alt_R", "Caps_Lock", "Tab",
            "Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next",
        ):
            return

        now = time.monotonic()
        if now - self._last_type_time < 0.12:  # 0.12초 딜레이 (초당 최대 약 8.3회 인정)
            return
        self._last_type_time = now

        self.controller.handle_stealth_typing(event)

    def _on_fake_text_return(self, event=None):
        line_start = self.fake_text.index("insert linestart")
        line_end = self.fake_text.index("insert lineend")
        raw_line = self.fake_text.get(line_start, line_end).strip()

        res = execute_secret_code(raw_line, self.data)
        if not res:
            return None  # 일반 엔터는 기존처럼 정상 줄바꿈

        replace_txt = res["message"]
        self.fake_text.delete(line_start, line_end)
        self.fake_text.insert(line_start, replace_txt)
        new_end = f"{line_start} + {len(replace_txt)} chars"
        self.fake_text.mark_set("insert", new_end)

        if res["has_reward"]:
            self.update_ui()
            if res["notice"]:
                self.label_payback_status.show_temp(
                    text=f"▶ [정산] 특별 영수증 반영 ({res['notice']}):",
                    fg="#2E8B57", duration_ms=2500
                )

        if res["keep"]:
            self.fake_text.insert("insert", "\n")
            self.save_memo_now()
        else:
            self.after(
                1200,
                lambda s=line_start, e=new_end: self._clear_secret_line(s, e)
            )

        return "break"

    def _clear_secret_line(self, start_idx, end_idx):
        try:
            self.fake_text.delete(start_idx, end_idx)
            self.save_memo_now()
        except Exception:
            pass

    # ==========================================
    # 2. 노션 토글 섹션 제어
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
        elif key == "skill":
            self.btn_toggle_skill.config(text=f"{'▼' if is_open else '▶'} 역량평가표")
            if is_open:
                self.skill_content.pack(fill=tk.X, pady=(2, 2))
                self._refresh_skill_tab()
            else:
                self.skill_content.pack_forget()
        elif key == "vault":
            self.btn_toggle_vault.config(text=f"{'▼' if is_open else '▶'} 보안 점검")
            if is_open:
                self.vault_content.pack(fill=tk.X, pady=(2, 2))
                self.vault_memo_zone.pack(fill=tk.BOTH, expand=True, pady=(2, 4))
                self._rebuild_vault(force=True)
                self.vault_memo.see("end")
            else:
                self.vault_content.pack_forget()
                self.vault_memo_zone.pack_forget()
                self._vault_abort_armed = False
        elif key == "ship":
            if is_open:
                self.ship_content.pack(fill=tk.X, pady=(2, 2))
                self._rebuild_ship(force=True)
            else:
                self.ship_content.pack_forget()
                self._ship_pick_board = None
                self._ship_pick_agents = []
        elif key == "ach":
            if is_open:
                self.ach_content.pack(fill=tk.X, pady=(2, 2))
                self._refresh_stealth_achievements(force=True)
            else:
                self.ach_content.pack_forget()
                self._refresh_stealth_achievements()
        self.update_ui()

    # ------------------------------------------
    # 택배 배송 조회 (비밀 작전) - 다이소 탭
    # ------------------------------------------
    def _ship_text_btn(self, text, cmd, fg="#000000"):
        btn = tk.Button(
            self.ship_rows, text=text, font=("Malgun Gothic", 9), bg="#FFFFFF",
            activebackground="#FFFFFF", fg=fg, activeforeground=fg, bd=0,
            highlightthickness=0, anchor="w", cursor="hand2", command=cmd
        )
        btn.pack(fill=tk.X)
        return btn

    @staticmethod
    def _ship_letter(idx):
        return chr(ord("A") + idx) if idx < 26 else str(idx + 1)

    def _rebuild_ship(self, force=False):
        """택배 섹션을 다시 그린다. 진행/의뢰/선택 상태가 바뀌었을 때만."""
        now = time.time()
        snapshot = (
            tuple((m.get("uid"), now >= m["end_time"]) for m in self.data.active_missions),
            tuple(b.get("board_id") for b in self.data.mission_board),
            self._ship_pick_board, tuple(self._ship_pick_agents), len(self.data.graduates),
        )
        if not force and snapshot == self._ship_snapshot:
            return
        self._ship_snapshot = snapshot
        for w in self.ship_rows.winfo_children():
            w.destroy()
        self._ship_timer_labels = []

        # 1) 배송 중 / 도착
        for idx, m in enumerate(self.data.active_missions):
            names = ", ".join(
                ag["name"] for aid in m.get("agent_ids", [])
                if (ag := self.data.get_agent_by_id(aid)))
            if now >= m["end_time"]:
                self._ship_text_btn(
                    f"  [V] 택배 {self._ship_letter(idx)} 도착 ({names}) - 수령 확인",
                    lambda uid=m["uid"]: self.on_ship_claim(uid), fg="#2E8B57")
            else:
                lbl = tk.Label(self.ship_rows, text="", font=("Malgun Gothic", 9),
                               bg="#FFFFFF", fg="#555555", anchor="w")
                lbl.pack(fill=tk.X)
                self._ship_timer_labels.append(
                    (m["end_time"], lbl, f"  [>] 택배 {self._ship_letter(idx)} 배송 중 ({names})"))
        self._update_ship_timers()

        # 2) 발송 대기 목록
        can_send = len(self.data.active_missions) < MAX_CONCURRENT_MISSIONS
        if not can_send:
            tk.Label(self.ship_rows, text="  ※ 동시 발송 한도에 도달했습니다.", font=("Malgun Gothic", 8),
                     bg="#FFFFFF", fg="#A0A0A0", anchor="w").pack(fill=tk.X)
            return
        free_agents = [ag for ag in self.data.graduates
                       if self.data.get_agent_status(ag["id"])[0] != "mission"]
        for idx, b in enumerate(self.data.mission_board):
            hours = b["duration_sec"] // 3600
            picked = (self._ship_pick_board == b["board_id"])
            mark = "V" if picked else " "
            self._ship_text_btn(
                f"  [{mark}] 발송 신청: 화물 {self._ship_letter(idx)} ({hours}h)",
                lambda bid=b["board_id"]: self.on_ship_pick_board(bid),
                fg="#000000" if free_agents else "#A0A0A0")
            if not picked:
                continue
            if not free_agents:
                tk.Label(self.ship_rows, text="      ※ 배정 가능한 담당자가 없습니다.", font=("Malgun Gothic", 8),
                         bg="#FFFFFF", fg="#A0A0A0", anchor="w").pack(fill=tk.X)
                continue
            for ag in free_agents:
                on = ag["id"] in self._ship_pick_agents
                tag = " (현장 겸직)" if self.data.get_agent_slot(ag["id"]) else ""
                self._ship_text_btn(
                    f"      [{'V' if on else ' '}] 담당자 {ag['name']}{tag}",
                    lambda aid=ag["id"]: self.on_ship_pick_agent(aid), fg="#333333")
            send_ok = 1 <= len(self._ship_pick_agents) <= 3
            self._ship_text_btn(
                f"      → 발송 요청 ({len(self._ship_pick_agents)}/3명)",
                self.on_ship_send, fg="#4682B4" if send_ok else "#A0A0A0")

    def _update_ship_timers(self):
        now = time.time()
        for end_time, lbl, prefix in self._ship_timer_labels:
            rem = max(0, int(end_time - now))
            hh, r = divmod(rem, 3600)
            mm, ss = divmod(r, 60)
            lbl.config(text=f"{prefix} - 도착까지 {hh:02d}:{mm:02d}:{ss:02d}")

    def on_ship_pick_board(self, board_id):
        if self._ship_pick_board == board_id:
            self._ship_pick_board, self._ship_pick_agents = None, []
        else:
            self._ship_pick_board, self._ship_pick_agents = board_id, []
        self._rebuild_ship()

    def on_ship_pick_agent(self, agent_id):
        if agent_id in self._ship_pick_agents:
            self._ship_pick_agents.remove(agent_id)
        elif len(self._ship_pick_agents) < 3:
            self._ship_pick_agents.append(agent_id)
        else:
            self.label_ship_status.show_temp(text="※ 담당자는 최대 3명까지 배정됩니다.", fg="#B8860B", duration_ms=2500)
        self._rebuild_ship()

    def on_ship_send(self):
        if not (1 <= len(self._ship_pick_agents) <= 3) or not self._ship_pick_board:
            self.label_ship_status.show_temp(text="※ 담당자를 1~3명 배정해 주세요.", fg="#B8860B", duration_ms=2500)
            return
        res = self.data.start_squad_mission(self._ship_pick_board, list(self._ship_pick_agents))
        msgs = {
            "started": ("※ 발송 접수 완료.", "#2E8B57"),
            "max_missions": ("※ 동시 발송 한도에 도달했습니다.", "#DC143C"),
            "agent_busy": ("※ 이미 배송 중인 담당자가 있습니다.", "#DC143C"),
        }
        text, fg = msgs.get(res, ("※ 발송할 수 없는 화물입니다.", "#DC143C"))
        self.label_ship_status.show_temp(text=text, fg=fg, duration_ms=2500)
        if res == "started":
            self._ship_pick_board, self._ship_pick_agents = None, []
            self.controller.update_ui_display()
        self._rebuild_ship(force=True)

    def on_ship_claim(self, mission_uid):
        res = self.data.claim_squad_mission(mission_uid)
        if res.get("status") == "claimed":
            self.label_ship_status.show_temp(
                text=f"※ 수령 완료 · 정산 +{format_number(res['churu_reward'])}원",
                fg="#2E8B57", duration_ms=4000)
            self.controller.update_ui_display()
            self.controller.check_and_notify_achievements()
        self._rebuild_ship(force=True)

    # ------------------------------------------
    # 보안 점검 (자물쇠 게임) - 업무 탭
    # ------------------------------------------
    VAULT_ALIAS = {
        "sim": "테스트 계정",
        "standard": "간식함 계정",
        "core_sim": "서버 모의 점검",
        "core": "코어 서버 계정",
    }

    def _vault_label(self, text, fg="#333333", bold=False, size=9):
        lbl = tk.Label(self.vault_rows, text=text, font=("Malgun Gothic", size, "bold" if bold else "normal"),
                       bg="#FFFFFF", fg=fg, anchor="w", justify=tk.LEFT, wraplength=420)
        lbl.pack(fill=tk.X)
        return lbl

    def _vault_btn(self, parent, text, cmd, fg="#000000", side=None, bold=False):
        btn = tk.Button(parent, text=text, font=("Malgun Gothic", 9, "bold" if bold else "normal"),
                        bg="#FFFFFF", activebackground="#F0F0F0", fg=fg, activeforeground=fg,
                        bd=0, highlightthickness=0, anchor="w", cursor="hand2", command=cmd)
        if side:
            btn.pack(side=side, padx=(0, 4))
        else:
            btn.pack(fill=tk.X)
        return btn

    def _rebuild_vault(self, force=False):
        sess = self.data.vault_session
        snapshot = (
            None if not sess else (sess["tier"], sess["turn"], len(sess.get("history", [])),
                                   tuple(sorted(sess.get("memo_marks", {}).items()))),
            self.data.vault_keys, self.data.core_keys, len(self.data.graduates), self._vault_abort_armed,
        )
        if not force and snapshot == self._vault_snapshot:
            return
        self._vault_snapshot = snapshot
        typed = self.vault_entry.get() if (self.vault_entry and sess) else ""
        for w in self.vault_rows.winfo_children():
            w.destroy()
        self.vault_entry = None
        if sess:
            self._render_vault_active(sess, typed)
        else:
            self._render_vault_lobby()

    def _render_vault_lobby(self):
        self._vault_label(
            f"계정 비밀번호 재설정 대상 선택  (인증 토큰 {self.data.vault_keys}개 · 코어 토큰 {self.data.core_keys}개)",
            fg="#8B4513", bold=True)
        has_hard = len(self.data.graduates) > 0
        for tier, cfg in VAULT_TIERS.items():
            if cfg.get("hard_only") and not has_hard:
                continue
            is_core = cfg.get("key_type") == "core"
            have = self.data.core_keys if is_core else self.data.vault_keys
            ok = have >= cfg["key_cost"]
            token = "코어 토큰" if is_core else "토큰"
            cost_txt = f"{token} {cfg['key_cost']}" if cfg["key_cost"] else "무료"
            self._vault_btn(
                self.vault_rows,
                f"  [{' ' if ok else 'X'}] {self.VAULT_ALIAS.get(tier, tier)} ({cfg['digits']}자리 · 시도 {cfg['max_turns']}회) - {cost_txt}",
                lambda t=tier: self.on_vault_start(t), fg="#000000" if ok else "#A0A0A0")

    def _render_vault_active(self, sess, typed=""):
        n = sess["digits"]
        rem = sess["max_turns"] - sess["turn"]
        name = self.VAULT_ALIAS.get(sess["tier"], sess["tier"])
        self._vault_label(f"대상: {name} ({n}자리 · 중복 없음)   남은 시도 {rem}/{sess['max_turns']}",
                          fg="#8B4513", bold=True)

        self._vault_label("■ 비밀번호 정책 안내", fg="#333333", bold=True)
        clues = sess["all_clues"][:sess["unlocked_clues"]] + sess.get("skill_logs", [])
        for c in clues:
            self._vault_label(f"  {c}", fg="#555555", size=8)

        if sess.get("history"):
            self._vault_label("■ 변경 이력", fg="#333333", bold=True)
            for h in sess["history"]:
                digits = " ".join(map(str, h["digits"]))
                self._vault_label(f"  {h['turn']}차  {digits}   → 자리 일치 {h['sync']} / 포함 {h['exist']}",
                                  fg="#555555", size=8)

        # 숫자 메모: 클릭할 때마다 (표시 없음 → 제외 → 확정 → 표시 없음)
        memo_row = tk.Frame(self.vault_rows, bg="#FFFFFF")
        memo_row.pack(fill=tk.X, pady=(4, 0))
        tk.Label(memo_row, text="메모:", font=("Malgun Gothic", 8), bg="#FFFFFF", fg="#888888").pack(side=tk.LEFT)
        marks = sess.get("memo_marks", {})
        for dgt in range(10):
            mk = marks.get(str(dgt))
            fg = "#C8C8C8" if mk == "no" else ("#2E8B57" if mk == "yes" else "#333333")
            self._vault_btn(memo_row, f"{'·' if mk == 'no' else ''}{dgt}{'✓' if mk == 'yes' else ''}",
                            lambda d=str(dgt): self.on_vault_memo(d), fg=fg, side=tk.LEFT, bold=(mk == "yes"))

        input_row = tk.Frame(self.vault_rows, bg="#FFFFFF")
        input_row.pack(fill=tk.X, pady=(4, 0))
        tk.Label(input_row, text="새 비밀번호:", font=("Malgun Gothic", 9), bg="#FFFFFF", fg="#333333").pack(side=tk.LEFT)
        self.vault_entry = tk.Entry(input_row, width=8, font=("Malgun Gothic", 10), bd=1, relief=tk.SOLID)
        self.vault_entry.pack(side=tk.LEFT, padx=(4, 6))
        if typed:
            self.vault_entry.insert(0, typed)
        self.vault_entry.bind("<Return>", lambda e: (self.on_vault_submit(), "break")[1])
        self._vault_btn(input_row, "[적용]", self.on_vault_submit, fg="#4682B4", side=tk.LEFT, bold=True)
        abort_txt = "[정말 취소? 토큰 미반환]" if self._vault_abort_armed else "[점검 취소]"
        self._vault_btn(input_row, abort_txt, self.on_vault_abort,
                        fg="#DC143C" if self._vault_abort_armed else "#888888", side=tk.RIGHT)

    def on_vault_start(self, tier):
        res = self.data.start_vault_session(tier, []).get("status")
        msgs = {
            "no_keys": ("※ 인증 토큰이 부족합니다.", "#DC143C"),
            "hard_only": ("※ 아직 접근 권한이 없는 계정입니다.", "#DC143C"),
            "invalid": ("※ 이미 진행 중인 점검이 있습니다.", "#B8860B"),
        }
        if res == "started":
            self.label_vault_status.show_temp(text="※ 재설정 절차를 시작합니다.", fg="#2E8B57", duration_ms=2000)
            self.controller.update_ui_display()
        else:
            text, fg = msgs.get(res, ("※ 시작할 수 없는 계정입니다.", "#DC143C"))
            self.label_vault_status.show_temp(text=text, fg=fg, duration_ms=2500)
        self._rebuild_vault(force=True)

    def on_vault_memo(self, digit_str):
        sess = self.data.vault_session
        if not sess:
            return
        marks = sess.setdefault("memo_marks", {})
        cur = marks.get(digit_str)
        nxt = "no" if cur is None else ("yes" if cur == "no" else None)
        if nxt is None:
            marks.pop(digit_str, None)
        else:
            marks[digit_str] = nxt
        self._rebuild_vault(force=True)

    def on_vault_submit(self):
        sess = self.data.vault_session
        if not sess or not self.vault_entry:
            return
        raw = self.vault_entry.get().strip().replace(" ", "")
        n = sess["digits"]
        if len(raw) != n or not raw.isdigit() or len(set(raw)) != n:
            self.label_vault_status.show_temp(text=f"※ 중복 없는 {n}자리 숫자를 입력해 주세요.",
                                              fg="#B8860B", duration_ms=2500)
            return
        self._vault_abort_armed = False
        res = self.data.submit_vault_guess([int(ch) for ch in raw])
        st = res.get("status")
        if st == "cracked":
            crate_map = {"normal": "일반", "rare": "희귀", "legend": "전설"}
            crate = f" · 보관함 {crate_map.get(res['crate'], '')} 상자 +1" if res.get("crate") else ""
            bonus = " (조기 완료 가산)" if res.get("is_genius") else ""
            self.label_vault_status.show_temp(
                text=f"※ 변경 완료 {res['turn']}차{bonus} · 정산 +{format_number(res['churu'])}원{crate}",
                fg="#2E8B57", duration_ms=6000)
            self.controller.update_ui_display()
            self.controller.check_and_notify_achievements()
        elif st == "failed":
            self.label_vault_status.show_temp(
                text=f"※ 변경 실패 · 기존 비밀번호: {res['answer']}", fg="#DC143C", duration_ms=6000)
            self.controller.update_ui_display()
        elif st == "continue":
            self.label_vault_status.show_temp(
                text=f"※ 불일치 · 자리 일치 {res['sync']} / 포함 {res['exist']}", fg="#555555", duration_ms=3000)
        self._rebuild_vault(force=True)

    def on_vault_abort(self):
        if not self.data.vault_session:
            return
        if not self._vault_abort_armed:
            self._vault_abort_armed = True
            self._rebuild_vault(force=True)
            self.after(3000, self._disarm_vault_abort)
            return
        self._vault_abort_armed = False
        self.data.vault_session = None
        self.data.save_game()
        self.label_vault_status.show_temp(text="※ 점검을 취소했습니다.", fg="#888888", duration_ms=2500)
        self.controller.update_ui_display()
        self._rebuild_vault(force=True)

    def _disarm_vault_abort(self):
        if self._vault_abort_armed:
            self._vault_abort_armed = False
            self._rebuild_vault(force=True)

    def _refresh_stealth_achievements(self, force=False):
        done_cnt, total_cnt = len(
            self.data.unlocked_achievements), len(ACHIEVEMENTS)
        arrow = "▼" if self.toggles["ach"] else "▶"
        self.btn_toggle_ach.config(
            text=f"{arrow} 영수증 스탬프 미션 ({done_cnt}/{total_cnt})")

        if self.current_tab != "shop" or not self.toggles["ach"]:
            return

        snapshot = (
            done_cnt,
            int(self.data.stats.get("pet_count", 0)),
            int(self.data.stats.get("stealth_seconds", 0) // 60),
            int(self.data.churu),
            int(self.data.stats.get("gacha_lose_streak", 0)),
            int(self.data.stats.get("vault_cracked", 0)),
            int(self.data.stats.get("missions_completed", 0)),
        )
        if not force and snapshot == self._last_ach_snapshot:
            return
        self._last_ach_snapshot = snapshot

        sorted_achs = sorted(
            ACHIEVEMENTS,
            key=lambda a: (
                1 if a["id"] in self.data.unlocked_achievements else 0)
        )

        lines = []
        for ach in sorted_achs:
            done = ach["id"] in self.data.unlocked_achievements
            if ach.get("secret", False) and not done:
                lines.append("  [ ] ??? - 비밀 미션 진행 중")
                continue
            cur = self.data.stats.get(ach["stat"], 0)
            prog = f"{int(cur // 60)}/{int(ach['goal'] // 60)}분" if "seconds" in ach[
                "stat"] else f"{format_number(min(cur, ach['goal']))}/{format_number(ach['goal'])}"
            rew_txt = format_achievement_reward(ach, short=True)
            lines.append(
                f"  [{'V' if done else ' '}] {ach['name']} ({'완료' if done else prog}) → {rew_txt}")

        yview = self.ach_text.yview()
        self.ach_text.config(state=tk.NORMAL)
        self.ach_text.delete("1.0", tk.END)
        self.ach_text.insert("1.0", "\n".join(lines))
        self.ach_text.yview_moveto(yview[0])
        self.ach_text.config(state=tk.DISABLED)

    # ==========================================
    # 3. 페이백(가챠) & 등급(환생/졸업/위약금) 핸들러
    # ==========================================

    def on_stealth_gacha(self, pct):
        if self.controller.is_gacha_spinning:
            return
        bet_amount = round(self.data.churu * (pct / 100.0), 2)
        start_res = self.controller.handle_gacha_start(bet_amount)
        if start_res.get("status") != "started":
            self.label_payback_status.show_temp(
                text="▶ [이벤트] 영수증 금액 부족 (응모 불가)", fg="#A0A0A0", duration_ms=2000)
            return

        self.label_payback_status.show_temp(
            text="▶ [이벤트] 영수증 포인트 조회 중...", fg="#808080", duration_ms=None)
        self.after(1500, lambda: self._finish_stealth_gacha(
            start_res["bet"], start_res["bet_ratio"]))

    def on_stealth_bonus_gacha(self):
        if self.controller.is_gacha_spinning:
            return
        start_res = self.controller.handle_bonus_gacha_start()
        if start_res.get("status") != "started":
            return
        self.label_payback_status.show_temp(
            text="▶ [성과금] 특별 포인트 조회 중...", fg="#2E8B57", duration_ms=None)
        self.after(1500, lambda: self._finish_stealth_gacha(
            start_res["bet"], 0.0))

    def _finish_stealth_gacha(self, bet_amount, bet_ratio):
        res = self.controller.handle_gacha_finish(bet_amount, bet_ratio)
        if not res:
            return
        status = res["status"]
        pay_str = format_number(res.get("payout", 0))
        actual_pct = int(
            round((res.get("payout", 0) / res["bet"]) * 100)) if res["bet"] > 0 else 0

        msg_map = {
            "jackpot": (f"▶ [당첨!] {actual_pct}% 페이백 (+{pay_str}원):", "#2E8B57"),
            "win": (f"▶ [성공] {actual_pct}% 페이백 (+{pay_str}원):", "#2E8B57"),
            "draw": (f"▶ [반환] 100% 원금 반환 ({pay_str}원):", "#4682B4"),
            "lose": (f"▶ [미당첨] 25% 부분 환급 ({pay_str}원):", "#808080"),
            "cursed": ("▶ [경고!] 멤버십 등급 보류 (위약금 발생):", "#DC143C"),
            "demoted": (f"▶ [강등!] 멤버십 {res.get('new_tier', 0)}등급으로 영구 하락:", "#8B0000"),
        }
        msg, color = msg_map.get(status, ("▶ [이벤트] 페이백:", "#555555"))
        self.label_payback_status.show_temp(
            text=msg, fg=color, duration_ms=3000)

    def on_top_right_btn_click(self):
        if self.data.is_cursed:
            self.controller.handle_pay_bail()
        else:
            self.controller.handle_rebirth()

    def on_rebirth_enter(self, event):
        self.is_rebirth_hovered = True
        if self.data.is_cursed:
            self.btn_hidden_rebirth.config(
                text=f"[위약금 {format_number(self.data.get_bail_cost())} 원 납부]")
            return
        if self.data.can_graduate_normal():
            self.btn_hidden_rebirth.config(text="[과정 최종 수료 처리]")
            return
        can_rebirth, milestone = self.data.check_next_rebirth_milestone()
        if can_rebirth in (True, False) and milestone is not None:
            self.btn_hidden_rebirth.config(
                text=f"[{self.data.rebirth_tier + 1}등급 기준: {format_number(int(milestone['req_churu']))} 원]"
            )

    def on_rebirth_leave(self, event):
        self.is_rebirth_hovered = False
        self.update_ui()

    # ==========================================
    # 4. UI 실시간 갱신
    # ==========================================
    def update_ui(self):
        self.label_hidden_churu.refresh()
        self._refresh_stealth_achievements()

        streak = self.data.stats.get("attendance_streak", 0)
        corp_cnt = self.data.get_total_corp_cards()
        self.label_stealth_leave.config(
            text=f"● 근태: 연속 {streak}일 | 연차 {self.data.leave_tickets}/{MAX_LEAVE_TICKETS}일"
        )
        self.label_stealth_corp.config(
            text=f"● 법카 잔여: {corp_cnt}장" if corp_cnt > 0 else "● 법카 잔여: 없음"
        )

        if self.data.graduates:
            is_hard = (self.data.active_mode == "hard")
            self.btn_stealth_ledger.config(
                text="[H]" if is_hard else "[N]")  # 짧게: N=가계부(노말), H=법인(하드)
            if not self.btn_stealth_ledger.winfo_ismapped():
                self.btn_stealth_ledger.pack(side=tk.RIGHT, padx=(2, 8), pady=(4, 0))
        elif self.btn_stealth_ledger.winfo_ismapped():
            self.btn_stealth_ledger.pack_forget()

        bonus_cnt = self.data.get_total_bonus_gacha()
        if bonus_cnt > 0:
            self.btn_stealth_bonus_gacha.config(
                text=f"[성과금({bonus_cnt})]", state=tk.NORMAL, fg="#2E8B57", cursor="hand2")
        else:
            self.btn_stealth_bonus_gacha.config(
                text="", state=tk.DISABLED, cursor="")

        if self.data.is_cursed:
            bail_cost = self.data.get_bail_cost()
            can_pay = self.data.churu >= bail_cost
            if not self.is_rebirth_hovered:
                self.btn_hidden_rebirth.config(
                    text=f"[!] 위약금 정산 ({format_number(bail_cost)}원)",
                    state="normal" if can_pay else "disabled",
                    fg="#DC143C" if can_pay else "#B0BEC5",
                    activeforeground="#DC143C", cursor="hand2" if can_pay else "arrow"
                )
        elif self.data.can_graduate_normal():
            if not self.is_rebirth_hovered:
                self.btn_hidden_rebirth.config(
                    text="[★] 최종 수료: 비밀 아지트 개방", state="normal",
                    fg="#8E24AA", activeforeground="#8E24AA", cursor="hand2"
                )
        else:
            can_rebirth, _ = self.data.check_next_rebirth_milestone()
            if can_rebirth is True:
                base_text, state_val, fg_val, cursor_val = "[!] 신세계 멤버십 등급 갱신", "normal", "#D81B60", "hand2"
            elif can_rebirth == "max_tier":
                base_text, state_val, fg_val, cursor_val = "최고 멤버십 등급 (VIP)", "disabled", "#9E9E9E", "arrow"
            else:
                base_text, state_val, fg_val, cursor_val = "신세계 멤버십 등급 갱신", "disabled", "#9E9E9E", "arrow"

            if not (self.is_rebirth_hovered and can_rebirth in (True, False)):
                self.btn_hidden_rebirth.config(
                    text=base_text, state=state_val, fg=fg_val, activeforeground=fg_val, cursor=cursor_val
                )

        for key, cat in self.data.cats.items():
            btn = self.cat_buttons.get(key)
            if not btn:
                continue
            display_name = self.cat_map.get(key, cat['name'])
            if not self.data.is_hard_slot_unlocked(key):
                btn.config(text=f"  [-] {display_name} (품절 / 입고 대기 중)",
                           fg="#C0C0C0", activeforeground="#C0C0C0")
                continue
            if self.data.is_hard_slot_idle(key):
                btn.config(text=f"  [-] {display_name} (담당자 부재 / 발주 중지)",
                           fg="#C0C0C0", activeforeground="#C0C0C0")
                continue
            cost_1, cost_10 = format_number(
                cat["cost"]), format_number(cat["cost_ten"])
            mult, next_target = self.data.get_cat_milestone_info(cat["count"])
            count_str = f"{cat['count']}/{next_target}개" + (
                f", x{mult}" if mult > 1 else "") if next_target else f"{cat['count']}개, MAX x{mult}"
            can_buy = self.data.churu >= cat["cost"]
            btn.config(
                text=f"  [{' ' if can_buy else 'X'}] {display_name} ({count_str}) / {cost_1} | 10개 묶음 {cost_10}",
                fg="#000000" if can_buy else "#A0A0A0", activeforeground="#000000" if can_buy else "#A0A0A0"
            )

        for key, upg in self.data.upgrades.items():
            btn = self.upg_buttons.get(key)
            if not btn:
                continue
            display_name = self.name_map.get(key, upg['name'])
            card_tag = " (법)" if corp_cnt > 0 else ""
            if self.data.is_upgrade_maxed(key):
                btn.config(text=f"  [V] {display_name} (구매 완료 / MAX)",
                           fg="#2E8B57", activeforeground="#2E8B57")
            else:
                can_buy = self.data.churu >= upg["cost"]
                btn.config(
                    text=f"  [{' ' if can_buy else 'X'}] {display_name} ({upg['level']}개) / {format_number(upg['cost'])}{card_tag}",
                    fg="#000000" if can_buy else "#A0A0A0", activeforeground="#000000" if can_buy else "#A0A0A0"
                )

        if self.data.graduates:
            if not self.ship_zone.winfo_ismapped():
                self.ship_sep.pack(fill=tk.X, pady=3)
                self.ship_zone.pack(fill=tk.X, padx=15, pady=1)
            active = len(self.data.active_missions)
            done = sum(1 for m in self.data.active_missions if time.time() >= m["end_time"])
            arrow = "▼" if self.toggles["ship"] else "▶"
            done_txt = f", 도착 {done}" if done else ""
            self.btn_toggle_ship.config(
                text=f"{arrow} 택배 배송 조회 (배송 {active}/{MAX_CONCURRENT_MISSIONS}{done_txt})")
            if self.current_tab == "upg" and self.toggles["ship"]:
                self._rebuild_ship()
                self._update_ship_timers()
        elif self.ship_zone.winfo_ismapped():
            self.ship_sep.pack_forget()
            self.ship_zone.pack_forget()

        if self.current_tab == "work":
            if self.toggles["skill"]:
                self._refresh_skill_tab()
            if self.toggles["vault"]:
                self._rebuild_vault()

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
        elif self.label_offline_notice.winfo_ismapped():
            self.label_offline_notice.pack_forget()
