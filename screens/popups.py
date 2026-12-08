# screens/popups.py
import ctypes
import tkinter as tk


def place_popup_beside_main(popup, root, width, height, gap=8):
    root.update_idletasks()
    rx, ry = root.winfo_x(), root.winfo_y()
    rw = root.winfo_width()

    try:
        user32 = ctypes.windll.user32
        vx = user32.GetSystemMetrics(76)
        vw = user32.GetSystemMetrics(78)
        right_limit = vx + vw
    except Exception:
        vx = 0
        right_limit = root.winfo_screenwidth()

    x = rx + rw + gap
    if x + width > right_limit:
        x = max(vx, rx - width - gap)

    popup.geometry(f"{width}x{height}+{x}+{ry}")


class ManualPopup(tk.Toplevel):
    """모드별(노말: 집사 매뉴얼 / 하드: 비밀 아지트 작전 교범) 설명서 팝업"""

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.is_hard = (controller.data.active_mode == "hard")

        bg_main = "#1E222D" if self.is_hard else "#FFF8DC"
        title_txt = "🌙 비밀 아지트 1급 기밀 작전 교범" if self.is_hard else "📖 말랑 고양이 키우기 - 집사 매뉴얼"

        self.title(title_txt)
        place_popup_beside_main(self, controller.root, 440, 690)
        self.configure(bg=bg_main)
        self.resizable(False, False)
        self.transient(controller.root)

        self._build_ui()

        self.bind("<Escape>", self._on_stealth_key)
        self.bind("<space>", self._on_stealth_key)

    def _on_stealth_key(self, event=None):
        self.destroy()
        self.controller.activate_stealth_mode()

    def _build_ui(self):
        bg_main = "#1E222D" if self.is_hard else "#FFF8DC"
        fg_title = "#FFD700" if self.is_hard else "#8B4513"
        txt_bg = "#161922" if self.is_hard else "#FFFFFF"
        txt_fg = "#E2E8F0" if self.is_hard else "#333333"

        tk.Label(
            self,
            text="🌙 비밀 아지트 1급 기밀 작전 교범" if self.is_hard else "📖 집사 생활 매뉴얼",
            font=("Malgun Gothic", 12, "bold"),
            bg=bg_main,
            fg=fg_title,
        ).pack(pady=(12, 6))

        container = tk.Frame(self, bg=bg_main)
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=4)

        txt = tk.Text(
            container,
            font=("Malgun Gothic", 9),
            bg=txt_bg,
            fg=txt_fg,
            wrap=tk.WORD,
            padx=14,
            pady=12,
            relief=tk.GROOVE,
            bd=2,
        )
        scrollbar = tk.Scrollbar(
            container, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=scrollbar.set)

        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        guide_content = self._get_hard_guide() if self.is_hard else self._get_normal_guide()
        txt.insert("1.0", guide_content)
        txt.config(state=tk.DISABLED)

        tk.Button(
            self,
            text="닫기",
            font=("Malgun Gothic", 9, "bold"),
            bg="#4A5568" if self.is_hard else "#708090",
            fg="#FFFFFF",
            width=16,
            command=self.destroy,
        ).pack(pady=(8, 12))

    def _get_normal_guide(self):
        return (
            "🚨 [1. 긴급 은신 및 루팡 수칙]\n"
            "• [Spacebar]: 상사 접근 시 0.1초 만에 메모장(Notepad)으로 위장합니다.\n"
            "• [Esc]: 안전이 확보되면 다시 고양이 집사로 복귀합니다.\n"
            "• 위장 타이핑 적립: 메모장 화면에서 타자를 치면 (스텔스 효율 × 33%)만큼 츄르가 적립됩니다.\n"
            "• 창 닫기(X): 시스템 트레이로 숨겨지며 백그라운드에서 계속 츄르가 적립됩니다.\n\n"
            "🐾 [2. 집사 기본기 및 출석 · 보호권 · 티켓]\n"
            "• 쓰다듬기: 고양이를 클릭하거나 [Enter] 키를 누를 때마다 클릭 파워만큼 츄르를 획득합니다.\n"
            "• 고양이 영입: 좌클릭(1마리) / 우클릭(10마리 한 번에 영입)을 지원합니다.\n"
            "• 주말 자동 패스: 토·일요일은 미접속해도 연속 출석이 유지됩니다.\n"
            "• 출석 보호권(최대 5장): 시작 시 2장 지급, 평일 3일 출석마다 1장씩 충전됩니다.\n\n"
            "💰 [3. 업그레이드 상점 가이드 (환생해도 유지)]\n"
            "• 무료 강화권: 업그레이드 항목을 [우클릭]하면 츄르 소모 없이 1레벨 무료 강화됩니다.\n"
            "• 젤리 장갑 / 마사지기: 클릭 파워 강화 (합산 10Lv마다 시너지 증폭)\n"
            "• 커피 믹스 야근: 메모장 위장 중 자동 생산 효율 증가\n"
            "• 자동 급식기: 트레이/최소화 숨김 중 생산 효율 증가\n"
            "• 캣닙 재배단지: 초당 생산량(CPS)과 클릭 파워를 동시에 펌핑합니다.\n"
            "• ⚠️ 환생해도 유지되지만, 10단계 졸업 시에는 0레벨로 초기화됩니다.\n\n"
            "🔐 [4. 츄르 간식함 자물쇠 추리]\n"
            "• 상단 [🔐 자물쇠]에서 연습용 자물쇠(무료, 일일 3회 보너스)와 고급 간식함(열쇠 1개)에 도전하세요.\n"
            "• 비밀 쪽지 힌트와 다이얼 소리(찰칵: 정위치 / 달그락: 자리다름)로 번호를 맞힙니다.\n"
            "• 2턴 이내에 해제하면 [직감 보너스]로 보상이 2배가 됩니다!\n\n"
            "🎰 [5. 황금 츄르 룰렛 & 고양이 천국 환생]\n"
            "• 안전 구간(35% 미만)은 극악 페널티가 면제되며, 35% 이상은 0.6% 저주 위험이 있습니다.\n"
            "• 환생 10단계를 모두 달성하면 특별한 비밀이 열립니다!"
        )

    def _get_hard_guide(self):
        return (
            "🌙 [1. 듀얼 월드 & 2회차 공용 계승 규칙]\n"
            "• 상단 전환 버튼으로 언제든 [집(노말)]과 [비밀 아지트(하드)]를 오갈 수 있습니다.\n"
            "• 비활성 모드에서도 백그라운드 자동 생산(기본 50%, 스킬 강화 시 최대 100%)이 가동됩니다.\n"
            "• 공용 스킬 트리(🌟 SP), 비밀 유물(🏺), 부티크 컬렉션, 업적 보너스는 모든 모드에 영구 적용됩니다.\n\n"
            "🕵️ [2. 요원 졸업 스펙 & 현장 3슬롯 배치]\n"
            "• 노말 10단계 졸업 시 현재 착용 외형 그대로 아지트 요원증에 영구 등록됩니다.\n"
            "• 졸업하면 노말 진행(츄르·고양이·환생 단계·업그레이드·외형)은 처음부터 다시 시작합니다.\n"
            "• 털색 → 4대 특기(🔑첩보 / 🤝사교 / 🧭탐험 / 🔮신비) 및 작전 보상 시너지\n"
            "• 무늬 → 환경 기동 가속(야외/도심/전체)  |  모자 → 전술 장비 시간 단축\n"
            "• 현장 1·2·3번 슬롯에 배치된 요원은 아지트(하드 모드) CPS 배율을 대폭 증폭시킵니다.\n\n"
            "🚀 [3. 소대 비밀 작전 파견 (`🌐 작전파견` → 작전 탭)]\n"
            "• 최대 2팀 동시 파견, 1~3인 소대 조합에 따라 [무지개 위장조], [도플갱어], [황금 특공대] 시너지가 발동합니다.\n"
            "• 파견 완료 시 아지트 츄르와 함께 간식함/금고 열쇠가 확정 지급(A등급 +1개, S·SSS등급 +2개)됩니다.\n\n"
            "👑 [4. 중앙은행 코어 금고 해킹 (`🔐 자물쇠` → 금고 탭)]\n"
            "• 열쇠 2개를 소모해 5자리·6턴 고난이도 코어 금고에 침투합니다.\n"
            "• 졸업 요원 최대 2명을 해킹 서포터로 편성해 고유 스킬(⚡ 2 EP)을 활용할 수 있습니다.\n"
            "• 2턴 이내 해독 성공 시 [천재 해커 보너스]로 SP와 전설 밀수 상자를 2배로 획득합니다.\n\n"
            "📦 [5. 밀수 상자 더블 업 감정 & 비밀 유물 도감]\n"
            "• 감정 탭에서 [2배 감정 도전] 성공 시 보상 2배 + 유물 확률 +15%p (실패 시 20% 파편 회수).\n"
            "• 비밀 유물(총 8종) 최초 발견 시 +1 SP가 지급되며, 중복 획득 시 최대 Lv.5까지 승급합니다."
        )
