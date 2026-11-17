# main.py
import tkinter as tk
from tkinter import messagebox, simpledialog
import threading
import os
import sys
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as item
from core.game_data import GameData, format_number
from screens.main_screen import MainGameScreen
from screens.upgrade_screen import UpgradeShopScreen
from screens.gacha_screen import GachaScreen
from screens.stealth_screen import StealthScreen
from config import ACHIEVEMENTS, format_achievement_reward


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
        self.is_gacha_spinning = False  # 통합 가챠 회전 상태 플래그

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
            item('열기', lambda icon, item: self.root.after(
                0, self.show_from_tray), default=True),
            item('종료', lambda icon, item: self.root.after(0, self.exit_app))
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
        self.data.save_game(force_sync=True)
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
        self.flush_pending_achievements()

    def exit_app(self, icon=None, item=None):
        for loop_id in self._loops.values():
            if loop_id:
                try:
                    self.root.after_cancel(loop_id)
                except Exception:
                    pass
        self._loops.clear()

        self.data.save_game(force_sync=True)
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

    def _format_daily_bonus_lines(self, daily_bonus):
        if not daily_bonus:
            return []
        lines = [
            f"💰 출근 수당 ({daily_bonus['daily_mins']}분치): +{format_number(daily_bonus['daily_churu'])} 츄르!"
        ]
        if daily_bonus.get("corp_state") == "permanent":
            lines.append("💳 [법인카드 찬스] 획득! (업그레이드 우클릭 시 무료 강화)")
        elif daily_bonus.get("corp_state") == "temp":
            lines.append("💳 [임시 법인카드] 추가 획득! (한도 초과분 — 게임 종료 시 소멸!)")

        if daily_bonus.get("gacha_state") == "permanent":
            lines.append("🎟️ [성과금 티켓] 획득! (가챠 화면에서 무료 룰렛 1회 가능)")
        elif daily_bonus.get("gacha_state") == "temp":
            lines.append("🎟️ [임시 성과금 티켓] 추가 획득! (한도 초과분 — 게임 종료 시 소멸!)")
        return lines

    def deactivate_stealth_mode(self, event=None):
        if self.data.is_stealth:
            self.main_screen.close_all_popups()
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
            entry_res = self.data.claim_main_entry_rewards()
            self.update_ui_display()

            msgs = []
            if entry_res.get("used_leaves", 0) > 0:
                msgs.append(
                    f"🏖️ 연차 {entry_res['used_leaves']}장 자동 사용! 연속 출석이 방어되었다냥! (잔여: {self.data.leave_tickets}장)"
                )

            broken_streak = entry_res.get("broken_streak", 0)
            if broken_streak > 0:
                cost = self.data.get_leave_ticket_cost()
                cost_str = format_number(cost)

                if self.data.churu >= cost:
                    want_recover = messagebox.askyesno(
                        "🚨 연속 출석 끊김 위기!",
                        f"보유 연차가 부족해 연속 {broken_streak}일 출석이 초기화되었다냥!\n\n"
                        f"지금 긴급 연차 사유서를 구매해 복구할까요?\n"
                        f"• 복구 비용: {cost_str} 츄르 (보유: {format_number(self.data.churu)} 츄르)\n"
                        f"• 복구 시 연속 {broken_streak + 1}일차로 즉시 이어집니다!"
                    )
                    if want_recover:
                        from datetime import date
                        rec_res = self.data.recover_streak_with_leave(
                            broken_streak, date.today().weekday() < 5
                        )
                        self.update_ui_display()
                        msgs.append(
                            f"💸 긴급 연차 구매 완료! (-{cost_str} 츄르)\n"
                            f"📅 연속 출석 {self.data.stats['attendance_streak']}일차로 복구되었다냥!"
                        )
                        if rec_res.get("status") == "earned":
                            msgs.append(
                                f"🎁 평일 3일 출석 보너스! 연차 휴가권 +1장 지급! (보유: {self.data.leave_tickets}장)"
                            )
                        msgs.extend(self._format_daily_bonus_lines(rec_res))
                    else:
                        msgs.append("💦 복구를 포기해 연속 출석 1일차부터 다시 시작한다냥!")
                        daily_bonus = self.data._roll_daily_attendance_bonuses(
                            1)
                        self.data.save_game()
                        self.update_ui_display()
                        msgs.extend(
                            self._format_daily_bonus_lines(daily_bonus))
                else:
                    msgs.append(
                        f"💦 연차 부족으로 연속 {broken_streak}일 출석이 초기화되었다냥!\n"
                        f"(긴급 복구 비용 {cost_str} 츄르 부족 → 1일차부터 재시작)"
                    )
                    daily_bonus = self.data._roll_daily_attendance_bonuses(1)
                    self.data.save_game()
                    self.update_ui_display()
                    msgs.extend(self._format_daily_bonus_lines(daily_bonus))
            else:
                if entry_res["attend_streak"]:
                    msgs.append(f"📅 연속 출석 {entry_res['attend_streak']}일차 달성!")
                if entry_res.get("earned_leave"):
                    msgs.append(
                        f"🎁 평일 3일 출석 보너스! 연차 휴가권 +1장 지급! (보유: {self.data.leave_tickets}장)"
                    )
                msgs.extend(self._format_daily_bonus_lines(
                    entry_res.get("daily_bonus")))

            if entry_res["offline"]:
                sec = entry_res["offline"]["seconds"]
                hrs, mins = sec // 3600, (sec % 3600) // 60
                churu_str = format_number(entry_res["offline"]["churu"])
                msgs.append(f"💤 부재중 보상 ({hrs}시간 {mins}분): +{churu_str} 츄르 획득!")

            if msgs:
                self.notify("🐾 집사 복귀 환영한다냥!", "\n\n".join(msgs))
            self.check_and_notify_achievements()
            self.flush_pending_achievements()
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

    def handle_upgrade_corp_card(self, key):
        result = self.data.buy_upgrade_with_corp_card(key)
        if result == "success":
            self.update_ui_display()
            self.check_and_notify_achievements()
        elif result == "no_card":
            self.notify("법인카드 없음", "보유 중인 법인카드가 없다냥!")

    def handle_bonus_gacha_start(self):
        if self.is_gacha_spinning:
            return {"status": "spinning"}
        res = self.data.start_bonus_gacha()
        if res.get("status") == "started":
            self.is_gacha_spinning = True
            self.update_ui_display()
        return res

    def handle_gacha_start(self, bet_amount):
        if self.is_gacha_spinning:
            return {"status": "spinning"}
        res = self.data.start_gacha(bet_amount)
        if res.get("status") == "started":
            self.is_gacha_spinning = True
            self.update_ui_display()
        return res

    def handle_gacha_finish(self, bet_amount, bet_ratio):
        self.is_gacha_spinning = False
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
        tick = getattr(self, "_save_tick_count", 0) + 1
        self._save_tick_count = tick

        if tick >= 6:  # 5초 * 6 = 30초마다 디스크 저장
            self._save_tick_count = 0
            try:
                self.data.save_game(force_sync=False)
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

    def _format_achievement_lines(self, ach_list):
        return "\n".join(
            f"• [{a['name']}] 달성! ({format_achievement_reward(a, short=True)})"
            for a in ach_list
        )

    def flush_pending_achievements(self):
        """스텔스/트레이 중이거나 이전 세션에서 못 보고 끈 업적을 일반 화면 복귀 시 일괄 알림"""
        if not getattr(self.data, "unseen_achievements", None):
            return
        if self.data.is_stealth or getattr(self.data, "is_hidden", False):
            return

        ach_map = {a["id"]: a for a in ACHIEVEMENTS}
        queued = [ach_map[aid]
                  for aid in self.data.unseen_achievements if aid in ach_map]

        self.data.unseen_achievements.clear()
        self.data.save_game()

        if queued:
            msg = "은밀하게 작업하는 동안 새로운 업적을 달성했다냥!\n\n" + \
                self._format_achievement_lines(queued)
            self.notify("🏆 밀린 업적 일괄 달성!", msg)

    def check_and_notify_achievements(self):
        newly = self.data.evaluate_achievements()
        if newly:
            self.update_ui_display()
            self.main_screen.refresh_achievement_popup()
            self.main_screen.refresh_customize_popup()
            if not self.data.is_stealth and not getattr(self.data, "is_hidden", False):
                self.data.unseen_achievements.clear()
                self.data.save_game()
                self.notify("🏆 업적 달성!", self._format_achievement_lines(newly))


if __name__ == "__main__":
    window = tk.Tk()
    app = CuteCatGameApp(window)
    window.mainloop()
