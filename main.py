# main.py
import tkinter as tk
from tkinter import messagebox, simpledialog
import threading
import os
import sys
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as item
from game_data import GameData, format_number
from screens.main_screen import MainGameScreen
from screens.upgrade_screen import UpgradeShopScreen
from screens.gacha_screen import GachaScreen
from screens.stealth_screen import StealthScreen


class CuteCatGameApp:
    def __init__(self, root):
        self.root = root
        self.data = GameData()

        self._loops = {}

        self.root.title("Notepad")
        self.root.geometry("450x640")
        self.bg_color = "#FFF5EE"
        self.root.configure(bg=self.bg_color)
        self.root.resizable(False, False)

        self.current_screen = "main"

        self.root.protocol("WM_DELETE_WINDOW", self.on_close_window)

        self.create_tray_icon()

        # 각 분리된 화면 뷰 컴포넌트 인스턴스 생성 및 빌드
        self.main_screen = MainGameScreen(self.root, self)
        self.upgrade_screen = UpgradeShopScreen(self.root, self)
        self.gacha_screen = GachaScreen(self.root, self)
        self.stealth_screen = StealthScreen(self.root, self)

        self.main_screen.cat_canvas.customize(**self.data.cat_style)

        # 초기 실행 시 스텔스 스크린 표시
        self.stealth_screen.pack(fill=tk.BOTH, expand=True)
        self.stealth_screen.fake_text.pack(
            fill=tk.BOTH, expand=True, padx=10, pady=0)

        self.data.is_stealth = True
        self.data.is_hidden = False
        self.stealth_screen.fake_text.focus_set()

        # 핫키 바인딩
        self.root.bind("<space>", self.activate_stealth_mode)
        self.root.bind("<Escape>", self.deactivate_stealth_mode)

        # 게임 루프 가동 시작
        self.update_ui_display()
        self.update_game()
        self.track_time_and_achievements_loop()
        self.auto_save_and_tray_loop()

    def notify(self, title, msg, kind="info"):
        """스텔스 모드나 트레이 숨김 상태가 아닐 때만 알림창 표시"""
        if self.data.is_stealth or getattr(self.data, "is_hidden", False):
            return
        if kind == "warning":
            messagebox.showwarning(title, msg)
        else:
            messagebox.showinfo(title, msg)

    def create_icon_image(self):
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))

        image_path = os.path.join(base_path, 'sticky-notes.png')

        try:
            image = Image.open(image_path)
        except FileNotFoundError:
            image = Image.new('RGB', (16, 16), color='#FFFFFF')

        dc = ImageDraw.Draw(image)
        dc.text((4, 2), "K", fill="#000000")
        return image

    def create_tray_icon(self):
        menu = (
            item('열기', self.show_from_tray, default=True),
            item('종료', self.exit_app)
        )

        self.tray_icon = pystray.Icon(
            "Memo_Fake", self.create_icon_image(), "Notepad", menu)

        self.tray_thread = threading.Thread(
            target=self.tray_icon.run, daemon=True)
        self.tray_thread.start()

    def on_close_window(self):
        if not self.data.is_stealth:
            self.hide_to_tray()
            return

        choice = messagebox.askyesnocancel(
            "Notepad",
            "메모장을 닫으시겠습니까?\n\n"
            "• [예]: 시스템 트레이로 최소화 (백그라운드 유지)\n"
            "• [아니오]: 저장 후 완전 종료\n"
            "• [취소]: 계속 작성하기"
        )

        if choice is True:
            self.hide_to_tray()
        elif choice is False:
            self.exit_app()

    def hide_to_tray(self):
        self.data.is_hidden = True
        self.data.save_game()
        self.root.withdraw()

    def show_from_tray(self, icon=None, item=None):
        self.data.is_hidden = False
        self.root.deiconify()
        self.root.focus_force()

        if self.data.is_stealth:
            self.root.title("Notepad")
        else:
            self.root.title("말랑 고양이 키우기 v1.1")

        self.update_ui_display()

    def exit_app(self, icon=None, item=None):
        for loop_id in self._loops.values():
            if loop_id:
                try:
                    self.root.after_cancel(loop_id)
                except Exception:
                    pass
        self._loops.clear()

        self.data.save_game()
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.destroy()

    # --- 라우팅 및 화면 전환 제어 ---
    def _hide_all_normal_screens(self):
        self.main_screen.pack_forget()
        self.upgrade_screen.pack_forget()
        self.gacha_screen.pack_forget()

    def show_upgrade_screen(self):
        if self.data.is_stealth:
            return
        self.current_screen = "upgrade"
        self._hide_all_normal_screens()
        self.upgrade_screen.pack(fill=tk.BOTH, expand=True)
        self.update_ui_display()

    def show_gacha_screen(self):
        if self.data.is_stealth:
            return
        self.current_screen = "gacha"
        self._hide_all_normal_screens()
        self.gacha_screen.set_percent(self.gacha_screen.bet_percent.get())
        self.gacha_screen.pack(fill=tk.BOTH, expand=True)
        self.update_ui_display()

    def show_main_screen(self):
        if self.data.is_stealth:
            return
        self.current_screen = "main"
        self._hide_all_normal_screens()
        self.main_screen.pack(fill=tk.BOTH, expand=True)
        self.update_ui_display()

    def activate_stealth_mode(self, event=None):
        # 이미 스텔스 모드라면 메모장 타이핑(Spacebar 등)을 방해하지 않고 즉시 종료
        if self.data.is_stealth:
            return

        self.data.stats["stealth_count"] += 1
        self.data.save_game()
        self._hide_all_normal_screens()

        self.stealth_screen.pack(fill=tk.BOTH, expand=True)
        self.stealth_screen.fake_text.pack(
            fill=tk.BOTH, expand=True, padx=10, pady=0)
        self.root.title("Notepad")
        self.data.is_stealth = True

        self.stealth_screen.update_ui()
        self.stealth_screen.fake_text.focus_set()
        self.main_screen.close_all_popups()

    def deactivate_stealth_mode(self, event=None):
        if self.data.is_stealth:
            self.stealth_screen.pack_forget()
            self.stealth_screen.fake_text.pack_forget()

            if self.current_screen == "main":
                self.main_screen.pack(fill=tk.BOTH, expand=True)
            elif self.current_screen == "upgrade":
                self.upgrade_screen.pack(fill=tk.BOTH, expand=True)
            elif self.current_screen == "gacha":
                self.gacha_screen.set_percent(
                    self.gacha_screen.bet_percent.get())
                self.gacha_screen.pack(fill=tk.BOTH, expand=True)

            self.root.title("말랑 고양이 키우기 v1.1")
            self.data.is_stealth = False
            self.update_ui_display()
        else:
            self.activate_stealth_mode()

    # --- 백엔드 데이터 액션 처리 ---
    def handle_rename_cat(self):
        if self.data.is_stealth:
            return
        new_name = simpledialog.askstring(
            "고양이 이름 변경",
            "새로운 고양이 이름을 입력해 주세요 (최대 10자):",
            initialvalue=self.data.cat_name,
            parent=self.root
        )
        if new_name is not None:
            clean_name = new_name.strip()
            if clean_name:
                self.data.cat_name = clean_name[:10]
                if self.data.cat_name != "밤티냥이":
                    self.data.stats["renamed_count"] = self.data.stats.get(
                        "renamed_count", 0) + 1
                self.data.save_game()
                self.update_ui_display()
                self.check_and_notify_achievements()

    def handle_apply_outfit(self, target_style):
        result = self.data.apply_outfit_bundle(target_style)
        if result in ("purchased", "equipped"):
            self.main_screen.cat_canvas.customize(**self.data.cat_style)
            self.update_ui_display()
            if hasattr(self.main_screen, "refresh_customize_popup"):
                self.main_screen.refresh_customize_popup()
                self.check_and_notify_achievements()
        elif result == "insufficient":
            self.notify("야옹-!", "선택한 코디를 모두 사기엔 츄르가 부족하다냥!")

    def handle_update_cat_style(self, **changes):
        self.main_screen.cat_canvas.customize(**changes)
        self.data.cat_style = self.main_screen.cat_canvas.get_style()
        self.data.save_game()

    def handle_cat_click(self, event):
        if self.data.pat_cat():
            self.main_screen.label_churu.config(
                text=f"🐾 츄르: {format_number(self.data.churu)} 개")
            self.main_screen.cat_canvas.bounce_animation()
            self.check_and_notify_achievements()

    def handle_buy(self, key):
        result = self.data.buy_cat(key)
        if result == "success":
            if self.data.is_stealth:
                self.data.stats["stealth_buy_count"] = self.data.stats.get(
                    "stealth_buy_count", 0) + 1
            self.update_ui_display()
            self.check_and_notify_achievements()
            self.data.save_game()
        elif result == "insufficient":
            self.notify("야옹-!", "츄르가 부족하다냥! 더 많이 쓰다듬어줘!")

    def handle_buy_ten(self, key):
        result = self.data.buy_cat_ten(key)
        if result == "success":
            if self.data.is_stealth:
                self.data.stats["stealth_buy_count"] = self.data.stats.get(
                    "stealth_buy_count", 0) + 1
            self.update_ui_display()
            self.check_and_notify_achievements()
            self.data.save_game()
        elif result == "insufficient":
            self.notify("야옹-!", "츄르가 부족하다냥!")

    def handle_upgrade_buy(self, key):
        result = self.data.buy_upgrade(key)
        if result == "success":
            if self.data.is_stealth:
                self.data.stats["stealth_buy_count"] = self.data.stats.get(
                    "stealth_buy_count", 0) + 1
            self.update_ui_display()
            self.check_and_notify_achievements()
            self.data.save_game()
        elif result == "insufficient":
            self.notify("야옹-!", "츄르가 부족하다냥!")

    def handle_gacha_start(self, bet_amount):
        res = self.data.start_gacha(bet_amount)
        if res.get("status") == "started":
            self.update_ui_display()
        return res

    def handle_gacha_finish(self, bet_amount, bet_ratio):
        res = self.data.resolve_gacha(bet_amount, bet_ratio)
        self.update_ui_display()
        self.check_and_notify_achievements()
        self.data.save_game()
        return res

    def handle_pay_bail(self):
        result = self.data.pay_bail()
        if result == "success":
            self.update_ui_display()
            self.check_and_notify_achievements()
            self.notify("🎉 저주 해제 완료!", "보석금을 지불하고 원래 환생 단계를 되찾았다냥!")
        elif result == "insufficient":
            bail_str = format_number(self.data.get_bail_cost())
            self.notify("츄르 부족", f"보석금 납부에 {bail_str} 츄르가 필요하다냥!")

    def handle_rebirth(self):
        """환생 시스템 처리 (일반/스텔스 통합)"""
        can_rebirth, milestone = self.data.check_next_rebirth_milestone()

        if can_rebirth == "cursed":
            bail_str = format_number(self.data.get_bail_cost())
            self.notify(
                "환생 불가", f"저주에 걸린 상태다냥! 먼저 가챠 화면에서 보석금({bail_str} 츄르)을 납부해줘!", kind="warning")
            return
        if can_rebirth == "max_tier":
            self.notify("전설의 집사", "이미 모든 환생 단계를 완료했다냥!")
            return
        if not can_rebirth:
            self.notify(
                "환생 불가", f"환생하려면 {format_number(milestone['req_churu'])} 츄르가 필요하다냥!")
            return

        if not self.data.is_stealth:
            confirm = messagebox.askyesno(
                "🔮 환생 진행",
                "고양이 천국으로 환생하시겠습니까?\n보유 츄르와 고양이가 리셋되며, 영구 보너스가 적용됩니다."
            )
            if not confirm:
                return

        if self.data.execute_rebirth() == "success":
            if not self.data.is_stealth:
                self.show_main_screen()
            self.update_ui_display()
            self.check_and_notify_achievements()
            self.notify("🎉 환생 성공!", "환생 완료! 생산 속도가 대폭 상승했다냥!")

    def handle_reset(self):
        if self.data.is_stealth:
            return
        if messagebox.askyesno("경고", "정말로 모든 게임 데이터를 초기화하시겠습니까?"):
            if messagebox.askyesno("최종 경고", "진짜로 영구 삭제됩니다!\n영입한 고양이와 모든 업그레이드가 사라집니다. 정말 진행할까요?"):
                self.data.reset_game()
                self.main_screen.cat_canvas.customize(**self.data.cat_style)
                self.show_main_screen()
                self.update_ui_display()
                messagebox.showinfo(
                    "초기화 완료", "모든 데이터가 깨끗하게 지워졌다냥! 처음부터 다시 시작하자냥!")

    def update_ui_display(self):
        """창이 화면에 렌더링 중일 때만 UI 동기화 유도"""
        if getattr(self.data, 'is_hidden', False):
            return

        if self.data.is_stealth:
            self.stealth_screen.update_ui()
        else:
            if self.current_screen == "main":
                self.main_screen.update_ui()
            elif self.current_screen == "upgrade":
                self.upgrade_screen.update_ui()
            elif self.current_screen == "gacha":
                self.gacha_screen.update_ui()

    def update_game(self):
        is_minimized = (self.root.state() == "iconic")
        is_withdrawn = (self.root.state() == "withdrawn")

        is_background = is_minimized or is_withdrawn
        self.data.is_hidden = is_background

        loop_delay = 1000 if is_background else 100
        self.data.produce_churu_tick()

        if not is_background:
            self.update_ui_display()

        self._loops["game"] = self.root.after(loop_delay, self.update_game)

    def auto_save_and_tray_loop(self):
        try:
            self.data.save_game()
        except Exception as e:
            print(f"자동 저장 중 오류: {e}")

        if hasattr(self, 'tray_icon') and self.tray_icon:
            try:
                clean_churu = int(self.data.churu)
                self.tray_icon.title = f"Notepad (임시 메모: {format_number(clean_churu)}자 작성됨)"
            except Exception as e:
                print(f"트레이 갱신 오류: {e}")

        self._loops["save"] = self.root.after(
            5000, self.auto_save_and_tray_loop)

    def track_time_and_achievements_loop(self):
        if self.data.is_stealth:
            self.data.stats["stealth_seconds"] += 1
        self.check_and_notify_achievements()
        self._loops["stat"] = self.root.after(
            1000, self.track_time_and_achievements_loop)

    def check_and_notify_achievements(self):
        newly = self.data.evaluate_achievements()
        if newly:
            self.update_ui_display()
            lines = []
            for a in newly:
                rew = a["reward"]
                reward_txt = rew[3] if len(rew) >= 4 else "히든 파츠 해금"
                lines.append(f"• [{a['name']}] 달성! ({reward_txt})")
            self.notify("🏆 업적 달성!", "\n".join(lines))


if __name__ == "__main__":
    window = tk.Tk()
    app = CuteCatGameApp(window)
    window.mainloop()
