# screens/backup_screen.py
import tkinter as tk
from core.game_data import format_number
from core.save_manager import SaveManager


class BackupScreen(tk.Frame):
    """일일 스냅샷 로그 조회 및 데이터 백섭(복구) 전용 화면"""

    # ==========================================
    # 1. 초기화 & 영역별 위젯 배치 (상단 -> 하단)
    # ==========================================
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#F5F5DC")
        self.controller = controller
        self.data = controller.data
        self.create_widgets()

    def create_widgets(self):
        # --- [영역 1] 상단 타이틀 · 안내 · 현재 세이브 요약 ---
        tk.Label(
            self, text="🕒 세이브 백업 & 복구 센터",
            font=("Malgun Gothic", 15, "bold"), bg="#F5F5DC", fg="#5C3317",
        ).pack(pady=(16, 4))

        tk.Label(
            self, text="하루 최초 접속 시점의 로그가 최대 5일까지 자동 보관됩니다.\n데이터 오류 발생 시 원하는 시점을 선택해 되돌릴 수 있습니다.",
            font=("Malgun Gothic", 9), bg="#F5F5DC", fg="#6E4B2A", justify=tk.CENTER,
        ).pack(pady=(0, 8))

        self.label_current = tk.Label(
            self, text="", font=("Malgun Gothic", 9, "bold"),
            bg="#FFF8DC", fg="#8B4513", relief=tk.GROOVE, bd=1, padx=10, pady=6,
        )
        self.label_current.pack(fill=tk.X, padx=22, pady=(0, 8))

        # --- [영역 2] 중앙 스냅샷 카드 리스트 컨테이너 ---
        self.list_frame = tk.Frame(self, bg="#F5F5DC")
        self.list_frame.pack(fill=tk.BOTH, expand=True, padx=22, pady=2)

        # --- [영역 3] 하단 메인 화면 복귀 버튼 ---
        self.btn_back = tk.Button(
            self, text="🔙 메인 화면으로 돌아가기", font=("Malgun Gothic", 10, "bold"),
            bg="#708090", fg="#FFFFFF", activebackground="#2F4F4F",
            height=2, cursor="hand2", command=self.controller.show_main_screen,
        )
        self.btn_back.pack(fill=tk.X, padx=22, pady=(8, 16))

    # ==========================================
    # 2. UI & 백업 스냅샷 목록 갱신
    # ==========================================
    def update_ui(self):
        mode_tag = "🌙 [비밀 아지트]" if self.data.active_mode == "hard" else "🏠 [집]"
        self.label_current.config(
            text=f"📌 현재 {mode_tag}: [{self.data.cat_name}] 환생 {self.data.rebirth_tier}단계 | 츄르 {format_number(self.data.churu)} 개"
        )

    def refresh_backup_list(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        backups = SaveManager(self.data).get_backup_list()
        if not backups:
            tk.Label(
                self.list_frame, text="아직 생성된 일일 백업 로그가 없습니다.\n(게임을 플레이하면 자동으로 백업이 쌓입니다!)",
                font=("Malgun Gothic", 10), bg="#FFFFFF", fg="#777777", relief=tk.GROOVE, pady=40,
            ).pack(fill=tk.X, pady=10)
            return

        for idx, item in enumerate(backups):
            card = tk.Frame(self.list_frame, bg="#FFFFFF",
                            relief=tk.GROOVE, bd=2, padx=10, pady=6)
            card.pack(fill=tk.X, pady=4)

            info_col = tk.Frame(card, bg="#FFFFFF")
            info_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            curse_tag = " [⚠️저주]" if item["is_cursed"] else ""
            tk.Label(
                info_col, text=f"{item['label']} ({item['time_str']} 저장)",
                font=("Malgun Gothic", 9, "bold"), bg="#FFFFFF",
                fg="#2F4F4F" if idx == 0 else "#555555", anchor="w",
            ).pack(fill=tk.X)

            tk.Label(
                info_col, text=f"🔮 환생 {item['rebirth_tier']}단계{curse_tag}  |  🐾 {format_number(item['churu'])} 츄르",
                font=("Malgun Gothic", 9, "bold"), bg="#FFFFFF", fg="#D2691E", anchor="w",
            ).pack(fill=tk.X, pady=(2, 0))

            unit_word = "요원 Lv합" if item.get("mode") == "hard" else "고양이"
            tk.Label(
                info_col, text=f"🏷 {item['cat_name']}  •  {unit_word} {item['total_cats']}  •  업적 {item['ach_cnt']}개",
                font=("Malgun Gothic", 8), bg="#FFFFFF", fg="#666666", anchor="w",
            ).pack(fill=tk.X)

            tk.Button(
                card, text="이 시점으로\n불러오기", font=("Malgun Gothic", 8, "bold"),
                bg="#4682B4", fg="#FFFFFF", activebackground="#2B547E",
                width=9, height=2, cursor="hand2",
                command=lambda it=item: self.controller.handle_restore_backup(
                    it),
            ).pack(side=tk.RIGHT, padx=(8, 0))
