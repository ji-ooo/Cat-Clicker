# main.py
import os
import sys
import threading
import tkinter as tk
from datetime import date
from tkinter import messagebox, simpledialog
from PIL import Image as PILImage, ImageDraw
import pystray
from pystray import MenuItem as item

from config import ACHIEVEMENTS, format_achievement_reward
from core.game_data import GameData, format_number
from core.mission_system import evaluate_agent_traits
from screens.backup_screen import BackupScreen
from screens.feature_screens import (
    AchievementScreen,
    CustomizeScreen,
    SecretMissionScreen,
    SkillTreeScreen,
    VaultScreen,
    LeaderSelectScreen,
)
from screens.gacha_screen import GachaScreen
from screens.main_screen import MainGameScreen
from screens.stealth_screen import StealthScreen
from screens.upgrade_screen import UpgradeShopScreen


class CuteCatGameApp:
    # ==========================================
    # 1. 앱 초기화 & 스크린 구성
    # ==========================================
    def __init__(self, root):
        self.root = root
        self.data = GameData()
        self._loops = {}

        self.root.title("Notepad")
        import ctypes
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "catgame.notepad.stealth.v1")
        except Exception:
            pass

        base_path = sys._MEIPASS if getattr(
            sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
        ico_path = os.path.join(base_path, 'app_icon.ico')
        if os.path.exists(ico_path):
            self.root.iconbitmap(default=ico_path)

        self.root.geometry("450x690")
        self.bg_color = "#FFF5EE"
        self.root.configure(bg=self.bg_color)
        self.root.resizable(False, False)

        self.current_screen = "main"
        self.is_gacha_spinning = False

        self.root.protocol("WM_DELETE_WINDOW", self.on_close_window)
        self.create_tray_icon()

        self.main_screen = MainGameScreen(self.root, self)
        self.upgrade_screen = UpgradeShopScreen(self.root, self)
        self.gacha_screen = GachaScreen(self.root, self)
        self.backup_screen = BackupScreen(self.root, self)
        self.customize_screen = CustomizeScreen(self.root, self)
        self.achievement_screen = AchievementScreen(self.root, self)
        self.skill_screen = SkillTreeScreen(self.root, self)
        self.mission_screen = SecretMissionScreen(self.root, self)
        self.vault_screen = VaultScreen(self.root, self)
        self.stealth_screen = StealthScreen(self.root, self)
        self.leader_screen = LeaderSelectScreen(self.root, self)

        self.main_screen.cat_canvas.customize(**self.data.cat_style)

        self.stealth_screen.pack(fill=tk.BOTH, expand=True)
        self.stealth_screen.fake_text.pack(
            fill=tk.BOTH, expand=True, padx=10, pady=0)

        self.data.is_stealth = True
        self.data.is_hidden = False
        self.stealth_screen.fake_text.focus_set()

        self.root.bind("<space>", self.activate_stealth_mode)
        self.root.bind("<Escape>", self.deactivate_stealth_mode)
        self.root.bind("<Return>", self.handle_enter_pat)

        self.update_ui_display()

        if self.data.hard_reset_notice:
            self.data.hard_reset_notice = False
            self.root.after(600, lambda: self.notify(
                "🔧 비밀 아지트 밸런스 패치",
                "하드모드 밸런스가 바뀌어 아지트 진행을 한 번 초기화했어요.\n"
                "• 초기화: 아지트 츄르·슬롯 레벨·업그레이드·환생 단계, 진행 중 작전·의뢰판·밀수 상자\n"
                "• 유지: 졸업 요원·현장 배치·대표 요원, 유물, 금고 열쇠, 스킬"))
        if self.data.skill_rework_refund:
            refund = self.data.skill_rework_refund
            self.data.skill_rework_refund = 0
            self.root.after(900, lambda: self.notify(
                "🌟 환생 스킬 개편",
                f"스킬이 '레벨이 오를수록 비용과 효과가 커지는' 방식으로 바뀌었어요.\n"
                f"• 투자했던 {refund} SP를 전부 돌려드렸어요. (보유: {self.data.skill_points} SP)\n"
                f"• 잠입/방치 계열은 ⚙️ 운영/시스템 계열로 바뀌었어요.\n"
                f"  (금고 보상 보너스 · 신속 파견 · 유물 연구소 · 그림자 배당금)\n"
                f"• 비활성 모드 백그라운드 생산은 75%로 고정돼요.\n\n"
                f"스킬 화면에서 다시 찍어 주세요!"))
        self.update_game()
        self.track_time_and_achievements_loop()
        self.auto_save_and_tray_loop()

    # ==========================================
    # 2. 시스템 트레이 & 윈도우 생명주기
    # ==========================================
    def create_icon_image(self):
        base_path = sys._MEIPASS if getattr(
            sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
        image_path = os.path.join(base_path, 'app_icon.ico')
        try:
            image = PILImage.open(image_path).convert("RGBA").resize((32, 32))
        except Exception:
            image = PILImage.new('RGBA', (32, 32), color='#FFFFFF')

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
        self.stealth_screen.save_memo_now()
        self.data.is_hidden = True
        self.data.save_game(force_sync=True)
        self.root.withdraw()

    def show_from_tray(self, icon=None, item=None):
        self.data.is_hidden = False
        self.root.deiconify()
        self.root.focus_force()
        self.root.title(
            "Notepad" if self.data.is_stealth else "말랑 고양이 키우기 v1.1")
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

        self.stealth_screen.save_memo_now()
        self.data.save_game(force_sync=True)
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.destroy()

    # ==========================================
    # 3. 일반 화면 네비게이션 (전환)
    # ==========================================
    def _hide_all_normal_screens(self):
        for scr in (
            self.main_screen,
            self.upgrade_screen,
            self.gacha_screen,
            self.backup_screen,
            self.customize_screen,
            self.achievement_screen,
            self.skill_screen,
            self.mission_screen,
            self.vault_screen,
            self.leader_screen,
        ):
            scr.pack_forget()

    def _switch_normal_screen(self, screen_key, screen_widget, on_enter=None):
        if self.data.is_stealth:
            return
        self.current_screen = screen_key
        self._hide_all_normal_screens()
        if on_enter:
            on_enter()
        screen_widget.pack(fill=tk.BOTH, expand=True)
        self.update_ui_display()

    def show_main_screen(self):
        self._switch_normal_screen("main", self.main_screen)

    def show_upgrade_screen(self):
        self._switch_normal_screen("upgrade", self.upgrade_screen)

    def show_gacha_screen(self):
        self._switch_normal_screen(
            "gacha", self.gacha_screen,
            lambda: self.gacha_screen.set_percent(
                self.gacha_screen.bet_percent.get())
        )

    def show_backup_screen(self):
        self._switch_normal_screen(
            "backup", self.backup_screen, self.backup_screen.refresh_backup_list
        )

    def show_customize_screen(self, from_graduate=False):
        def _enter():
            self.customize_screen.set_graduate_mode(from_graduate)
            self.customize_screen.reset_to_current()

        self._switch_normal_screen("customize", self.customize_screen, _enter)

    def show_achievement_screen(self):
        self._switch_normal_screen("achievement", self.achievement_screen)

    def show_skill_screen(self):
        self._switch_normal_screen("skill", self.skill_screen)

    def show_mission_screen(self):
        self._switch_normal_screen(
            "mission", self.mission_screen, self.mission_screen.refresh
        )

    def show_vault_screen(self):
        self._switch_normal_screen(
            "vault", self.vault_screen, self.vault_screen.refresh
        )

    # ==========================================
    # 4. 스텔스 모드 전환 & 복귀 보상 정산
    # ==========================================
    def activate_stealth_mode(self, event=None):
        if self.data.is_stealth:
            return
        if event is not None and event.widget.winfo_toplevel() != self.root:
            return

        self.data.stats["stealth_count"] += 1
        self.data.save_game()
        self._hide_all_normal_screens()

        self.stealth_screen.pack(fill=tk.BOTH, expand=True)
        self.stealth_screen.fake_text.pack(
            fill=tk.BOTH, expand=True, padx=10, pady=0)
        self.stealth_screen.select_tab("memo")  # 위장 전환 시 항상 메모 탭부터
        self.root.title("Notepad")
        self.data.is_stealth = True

        self.stealth_screen.update_ui()
        self.stealth_screen.fake_text.focus_set()
        self.main_screen.close_all_popups()

    def _format_daily_bonus_lines(self, daily_bonus):
        if not daily_bonus:
            return []
        lines = [
            f"💰 일일 간식비 ({daily_bonus['daily_mins']}분치): +{format_number(daily_bonus['daily_churu'])} 츄르!"
        ]
        if daily_bonus.get("corp_state") == "permanent":
            lines.append("🎫 [무료 강화권] 획득! (업그레이드 우클릭 시 무료 강화)")
        elif daily_bonus.get("corp_state") == "temp":
            lines.append("🎫 [임시 무료 강화권] 추가 획득! (한도 초과분 — 게임 종료 시 소멸!)")

        if daily_bonus.get("gacha_state") == "permanent":
            lines.append("🎟️ [행운의 룰렛권] 획득! (가챠 화면에서 무료 룰렛 1회 가능)")
        elif daily_bonus.get("gacha_state") == "temp":
            lines.append("🎟️ [임시 행운의 룰렛권] 추가 획득! (한도 초과분 — 게임 종료 시 소멸!)")

        if daily_bonus.get("got_vault_key"):
            lines.append(f"🔑 [간식함 열쇠] +1개 발견! (집 열쇠 보유: {self.data.modes['normal'].vault_keys}개)")
        return lines

    def deactivate_stealth_mode(self, event=None):
        if not self.data.is_stealth:
            self.activate_stealth_mode()
            return

        self.main_screen.close_all_popups()
        self.stealth_screen.pack_forget()
        self.stealth_screen.fake_text.pack_forget()

        screen_map = {
            "main": self.main_screen,
            "upgrade": self.upgrade_screen,
            "gacha": self.gacha_screen,
            "backup": self.backup_screen,
            "customize": self.customize_screen,
            "achievement": self.achievement_screen,
            "skill": self.skill_screen,
            "mission": self.mission_screen,
            "vault": self.vault_screen,
            "leader": self.leader_screen,
        }
        if self.current_screen == "gacha":
            self.gacha_screen.set_percent(self.gacha_screen.bet_percent.get())
        elif self.current_screen == "backup":
            self.backup_screen.refresh_backup_list()
        elif self.current_screen == "mission":
            self.mission_screen.refresh()

        target = screen_map.get(self.current_screen, self.main_screen)
        target.pack(fill=tk.BOTH, expand=True)

        self.root.title("말랑 고양이 키우기 v1.1")
        self.data.is_stealth = False

        if getattr(self.data, "save_locked", False):
            messagebox.showwarning(
                "⚠️ 세이브 파일 손상 감지",
                "기존 세이브 파일이 손상되어 자동 저장이 일시 잠겼습니다!\n"
                "현재 상태로 플레이한 내역은 저장되지 않습니다.\n\n"
                "하단 [🕒 백업] 센터에서 이전 시점 로그로 복구해 주세요!"
            )

        entry_res = self.data.claim_main_entry_rewards()
        self.update_ui_display()

        msgs = []
        if entry_res.get("used_leaves", 0) > 0:
            msgs.append(
                f"🛡️ 출석 보호권 {entry_res['used_leaves']}장 자동 사용! 연속 출석이 방어되었다냥! (잔여: {self.data.leave_tickets}장)"
            )

        broken_streak = entry_res.get("broken_streak", 0)
        if broken_streak > 0:
            cost = self.data.get_leave_ticket_cost()
            cost_str = format_number(cost)

            if self.data.churu >= cost and messagebox.askyesno(
                "🚨 연속 출석 끊김 위기!",
                f"보유한 출석 보호권이 부족해 연속 {broken_streak}일 출석이 초기화되었다냥!\n\n"
                f"지금 긴급 출석 보호권을 구매해 복구할까요?\n"
                f"• 복구 비용: {cost_str} 츄르 (보유: {format_number(self.data.churu)} 츄르)\n"
                f"• 복구 시 연속 {broken_streak + 1}일차로 즉시 이어집니다!"
            ):
                rec_res = self.data.recover_streak_with_leave(
                    broken_streak, date.today().weekday() < 5
                )
                self.update_ui_display()
                msgs.append(
                    f"💸 긴급 출석 보호권 구매 완료! (-{cost_str} 츄르)\n"
                    f"📅 연속 출석 {self.data.stats['attendance_streak']}일차로 복구되었다냥!"
                )
                if rec_res.get("status") == "earned":
                    msgs.append(
                        f"🎁 평일 3일 출석 보너스! 출석 보호권 +1장 지급! (보유: {self.data.leave_tickets}장)"
                    )
                msgs.extend(self._format_daily_bonus_lines(rec_res))
            else:
                reason = "복구를 포기해" if self.data.churu >= cost else f"긴급 복구 비용 {cost_str} 츄르 부족으로"
                msgs.append(
                    f"💦 {reason} 연속 {broken_streak}일 출석이 초기화되었다냥! (1일차부터 재시작)")
                daily_bonus = self.data._roll_daily_attendance_bonuses(1)
                self.data.save_game()
                self.update_ui_display()
                msgs.extend(self._format_daily_bonus_lines(daily_bonus))
        else:
            if entry_res["attend_streak"]:
                msgs.append(f"📅 연속 출석 {entry_res['attend_streak']}일차 달성!")
            if entry_res.get("earned_leave"):
                msgs.append(
                    f"🎁 평일 3일 출석 보너스! 출석 보호권 +1장 지급! (보유: {self.data.leave_tickets}장)"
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

    # ==========================================
    # 5. 유저 액션 핸들러 (쓰다듬기/코디/상점/가챠)
    # ==========================================
    def handle_cat_click(self, event=None):
        if self.data.is_stealth:
            return
        if self.data.pat_cat():
            self.main_screen.label_churu.config(
                text=f"🐾 츄르: {format_number(self.data.churu)} 개")
            self.main_screen.cat_canvas.bounce_animation()
            self.check_and_notify_achievements()

    def handle_enter_pat(self, event=None):
        if self.data.is_stealth or self.current_screen != "main":
            return
        if event is not None and isinstance(event.widget, (tk.Entry, tk.Text)):
            return
        self.handle_cat_click()

    def handle_stealth_typing(self, event=None):
        if not self.data.is_stealth:
            return
        if self.data.pat_cat():
            self.stealth_screen.label_hidden_churu.refresh()
            self.check_and_notify_achievements()

    def handle_rename_cat(self):
        if self.data.is_stealth:
            return
        new_name = simpledialog.askstring(
            "고양이 이름 변경",
            "새로운 고양이 이름을 입력해 주세요 (최대 10자):",
            initialvalue=self.data.cat_name,
            parent=self.root
        )
        if new_name is not None and new_name.strip():
            self.data.cat_name = new_name.strip()[:10]
            if self.data.active_mode == "hard":
                leader = self.data.get_hard_leader()
                if leader:
                    leader["name"] = self.data.cat_name
            if self.data.cat_name not in ("밤티냥이", "아지트 요원"):
                self.data.stats["renamed_count"] = self.data.stats.get(
                    "renamed_count", 0) + 1
            self.data.save_game()
            self.update_ui_display()
            self.check_and_notify_achievements()

    def handle_change_hard_leader(self):
        if self.data.is_stealth or self.data.active_mode != "hard":
            return
        if not self.data.graduates:
            self.notify("대표 교대", "아직 졸업한 요원이 없다냥!")
            return
        self._switch_normal_screen(
            "leader", self.leader_screen, self.leader_screen.open_for_leader
        )

    def show_agent_picker(self, slot_key):
        """현장 슬롯 배치용 얼굴 카드 선택 화면 (대표 교대 화면 재사용)"""
        if self.data.is_stealth or not self.data.graduates:
            return
        self._switch_normal_screen(
            "leader", self.leader_screen, lambda: self.leader_screen.open_for_slot(slot_key)
        )

    def handle_apply_outfit(self, target_style):
        result = self.data.apply_outfit_bundle(target_style)
        if result in ("purchased", "equipped"):
            self.main_screen.cat_canvas.customize(**self.data.cat_style)
            self.update_ui_display()
            self.check_and_notify_achievements()
        elif result == "insufficient":
            self.notify("야옹-!", "선택한 코디를 모두 사기엔 츄르가 부족하다냥!")

    def handle_update_cat_style(self, **changes):
        self.main_screen.cat_canvas.customize(**changes)
        self.data.cat_style = self.main_screen.cat_canvas.get_style()
        self.data.save_game()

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
        elif result == "no_agent":
            self.notify("휴업 중", "요원이 배치되지 않은 슬롯은 휴업 중이다냥! 먼저 요원을 배치해줘!")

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
        elif result == "no_agent":
            self.notify("휴업 중", "요원이 배치되지 않은 슬롯은 휴업 중이다냥! 먼저 요원을 배치해줘!")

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
            self.notify("무료 강화권 없음", "보유 중인 무료 강화권이 없다냥!")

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

    def handle_switch_mode(self):
        if self.data.is_stealth or getattr(self, "_mode_fx_running", False):
            return

        def _do_switch():
            self._mode_fx_running = False
            self.main_screen.btn_switch_mode.config(state=tk.NORMAL)
            if self.data.switch_mode():
                self.main_screen.cat_canvas.customize(**self.data.cat_style)
                self.show_main_screen()
                self.update_ui_display()

        if self.data.transition_fx_enabled and not getattr(self.data, "is_hidden", False):
            # 이동 연출을 보여준 뒤 실제 모드 전환 (연출 중 중복 클릭 방지)
            self._mode_fx_running = True
            self.main_screen.btn_switch_mode.config(state=tk.DISABLED)
            to_hard = (self.data.active_mode == "normal")
            self.main_screen.cat_canvas.play_mode_transition(to_hard, on_complete=_do_switch)
        else:
            _do_switch()

    def toggle_transition_fx(self):
        self.data.transition_fx_enabled = not self.data.transition_fx_enabled
        self.data.save_game()
        self.update_ui_display()

    def handle_rebirth(self):
        if self.data.can_graduate_normal():
            if not self.data.is_stealth and not messagebox.askyesno(
                "🔮 고양이 천국으로 환생 진행",
                "고양이 천국으로 환생하시겠습니까?\n보유 츄르와 고양이가 리셋되며, 영구 보너스가 적용됩니다."
            ):
                return
            self.handle_graduate()
            return

        can_rebirth, milestone = self.data.check_next_rebirth_milestone()
        if can_rebirth == "cursed":
            bail_str = format_number(self.data.get_bail_cost())
            self.notify(
                "환생 불가", f"저주에 걸린 상태다냥! 먼저 가챠 화면에서 보석금({bail_str} 츄르)을 납부해줘!", kind="warning"
            )
            return
        if can_rebirth == "max_tier":
            self.notify("전설의 집사", "이미 모든 환생 단계를 완료했다냥!")
            return
        if not can_rebirth:
            self.notify(
                "환생 불가", f"환생하려면 {format_number(milestone['req_churu'])} 츄르가 필요하다냥!")
            return

        if not self.data.is_stealth and not messagebox.askyesno(
            "🔮 환생 진행",
            "고양이 천국으로 환생하시겠습니까?\n보유 츄르와 고양이가 리셋되며, 영구 보너스가 적용됩니다."
        ):
            return

        prev_sp = self.data.skill_points
        if self.data.execute_rebirth() == "success":
            gained_sp = self.data.skill_points - prev_sp
            sp_notice = (
                f"\n🌟 최초 돌파 보너스: +{gained_sp} SP 획득! (보유: {self.data.skill_points} SP)"
                if gained_sp > 0 else ""
            )
            if not self.data.is_stealth:
                self.show_main_screen()
            self.update_ui_display()
            self.check_and_notify_achievements()
            self.notify("🎉 환생 성공!", f"환생 완료! 생산 속도가 대폭 상승했다냥!{sp_notice}")

    def handle_graduate(self):
        traits = evaluate_agent_traits(self.data.cat_style)
        if not self.data.is_stealth:
            want_dress = messagebox.askyesnocancel(
                "🎓 명예의 졸업 & 아지트 요원 등록",
                f"현재 착용한 외형 그대로 비밀 아지트 요원증에 영구 등록됩니다!\n"
                f"(졸업 후 아지트에서 첫 1회는 무료로 외형 변경이 가능합니다)\n\n"
                f"📋 [현재 요원 스펙 미리보기]\n"
                f"• 털색 특기(보상 시너지): {traits['specialty']}\n"
                f"• 무늬 기동({traits['pat_env']} 적응): {traits['pat_desc']}\n"
                f"• 모자 장비(시간 단축): {traits['hat_desc']}\n\n"
                f"⚠️ 졸업하면 집(노말)은 처음부터 다시 시작합니다.\n"
                f"   츄르 · 고양이 · 환생 단계 · 업그레이드 레벨 · 외형이 초기화됩니다.\n"
                f"   (꾸미기 보유 파츠, 업적, 스킬, 아지트 진행은 그대로 유지)\n\n"
                f"👉 [예]: 지금 모습 그대로 졸업 진행\n"
                f"👉 [아니오]: 🎨 꾸미기 상점 먼저 열어서 복장 맞추기\n"
                f"👉 [취소]: 졸업 보류"
            )
            if want_dress is None:
                return
            if want_dress is False:
                self.show_customize_screen(from_graduate=True)
                return

        is_first_discovery = (len(self.data.graduates) == 0)
        res = self.data.graduate_current_cat()
        if res.get("status") != "graduated":
            return

        agent = res["agent"]
        gained_sp = res.get("gained_sp", 0)
        sp_notice = (
            f"\n• 🌟 첫 졸업 기념 공용 스킬 포인트 +{gained_sp} SP 획득!"
            if gained_sp > 0 else ""
        )
        slot_names = {
            "cheese": "1번(치즈)", "samsek": "2번(삼색)", "black": "3번(올블랙)"}
        assigned_slot = res.get("assigned_slot")
        slot_notice = (
            f"현장 {slot_names[assigned_slot]} 슬롯에 자동 배치되었다냥!"
            if assigned_slot
            else "현장 슬롯이 모두 차 있어 [대기 요원]으로 등록되었다냥! (작전 파견 또는 현장 교대 가능)"
        )

        def _after_fx():
            if is_first_discovery:
                self.data.switch_mode("hard")
            self.main_screen.cat_canvas.customize(**self.data.cat_style)
            self.update_ui_display()
            self.check_and_notify_achievements()

            if is_first_discovery:
                self.notify(
                    "🌙 비밀 기지 발견! [말랑 비밀 아지트]",
                    f"고양이 천국인 줄 알았던 곳은 사실 전 세계 츄르를 모으는 비밀 기지였다냥!\n\n"
                    f"• 1호 [수습 요원] [{agent['name']}] ({agent['specialty']}) 영구 등록 완료!\n"
                    f"• 상단 전환 버튼으로 언제든 '집'과 '비밀 아지트'를 오갈 수 있다냥!{sp_notice}"
                )
            else:
                self.notify(
                    "🌙 말랑 비밀 아지트 요원 등록 완료!",
                    f"[{agent['name']}] ({agent['specialty']}) 요원이 명예의 전당에 영구 등록되었다냥!\n"
                    f"• {slot_notice}{sp_notice}"
                )

        if (self.data.transition_fx_enabled and not self.data.is_stealth
                and not getattr(self.data, "is_hidden", False)):
            self.main_screen.btn_rebirth.config(
                text="📡 비밀 통신 수신 중...", state=tk.DISABLED, bg="#141824"
            )
            self.main_screen.cat_canvas.play_secret_reveal_animation(
                on_complete=_after_fx)
        else:
            _after_fx()

    def handle_restore_backup(self, item):
        if self.data.is_stealth:
            return
        if not messagebox.askyesno(
            "🕒 백업 데이터 복구",
            f"[{item['label']}] ({item['time_str']} 저장) 시점으로 되돌릴까요?\n\n"
            f"• 환생 {item['rebirth_tier']}단계 / 보유 츄르 {format_number(item['churu'])} 개\n"
            f"• 현재 데이터는 안전을 위해 'before_restore.bak'으로 따로 보관됩니다."
        ):
            return

        if self.data.saver.restore_from_backup(item["path"]):
            self.main_screen.cat_canvas.customize(**self.data.cat_style)
            self.show_main_screen()
            self.update_ui_display()
            messagebox.showinfo("복구 완료", "선택한 시점의 로그로 무사히 복구되었다냥!")
        else:
            messagebox.showerror("복구 실패", "해당 백업 파일을 불러오는 데 실패했다냥!")

    def handle_reset(self):
        if self.data.is_stealth:
            return
        if messagebox.askyesno("경고", "정말로 모든 게임 데이터를 초기화하시겠습니까?") and messagebox.askyesno(
            "최종 경고", "진짜로 영구 삭제됩니다!\n영입한 고양이와 모든 업그레이드가 사라집니다. 정말 진행할까요?"
        ):
            self.data.reset_game()
            self.main_screen.cat_canvas.customize(**self.data.cat_style)
            self.show_main_screen()
            self.update_ui_display()
            messagebox.showinfo(
                "초기화 완료", "모든 데이터가 깨끗하게 지워졌다냥! 처음부터 다시 시작하자냥!")

    # ==========================================
    # 6. 메인 게임 루프 & 알림 유틸리티
    # ==========================================
    def notify(self, title, msg, kind="info"):
        if self.data.is_stealth or getattr(self.data, "is_hidden", False):
            return
        if kind == "warning":
            messagebox.showwarning(title, msg)
        else:
            messagebox.showinfo(title, msg)

    def update_ui_display(self):
        if getattr(self.data, 'is_hidden', False):
            return
        if self.data.is_stealth:
            self.stealth_screen.update_ui()
        else:
            screen_map = {
                "main": self.main_screen,
                "upgrade": self.upgrade_screen,
                "gacha": self.gacha_screen,
                "backup": self.backup_screen,
                "customize": self.customize_screen,
                "achievement": self.achievement_screen,
                "skill": self.skill_screen,
                "mission": self.mission_screen,
                "vault": self.vault_screen,
                "leader": self.leader_screen,
            }
            target = screen_map.get(self.current_screen)
            if target:
                target.update_ui()

    def update_game(self):
        is_background = (self.root.state() in ("iconic", "withdrawn"))
        self.data.is_hidden = is_background
        loop_delay = 1000 if is_background else 100

        self.data.produce_churu_tick()
        if not is_background:
            self.update_ui_display()

        self._loops["game"] = self.root.after(loop_delay, self.update_game)

    def auto_save_and_tray_loop(self):
        tick = getattr(self, "_save_tick_count", 0) + 1
        self._save_tick_count = tick
        if tick >= 6:
            self._save_tick_count = 0
            try:
                self.data.save_game(force_sync=False)
            except Exception as e:
                print(f"자동 저장 중 오류: {e}")

        if hasattr(self, 'tray_icon') and self.tray_icon:
            try:
                self.tray_icon.title = f"Notepad (임시 메모: {format_number(int(self.data.churu))}자 작성됨)"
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
            if not self.data.is_stealth and not getattr(self.data, "is_hidden", False):
                self.data.unseen_achievements.clear()
                self.data.save_game()
                self.notify("🏆 업적 달성!", self._format_achievement_lines(newly))


if __name__ == "__main__":
    window = tk.Tk()
    app = CuteCatGameApp(window)
    window.mainloop()
