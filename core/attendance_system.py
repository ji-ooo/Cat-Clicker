# attendance_system.py
import random
from datetime import date, timedelta
from config import (
    REBIRTH_MILESTONES,
    MAX_LEAVE_TICKETS,
    WEEKDAY_LEAVE_STEP,
    DAILY_CHURU_MINUTES,
    SPECIAL_TICKET_CHANCE,
)
from core.mission_system import MAX_VAULT_KEYS


class AttendanceSystem:
    def __init__(self, data):
        self.data = data

    def get_leave_ticket_cost(self):
        eff_tier = self.data.get_effective_rebirth_tier()
        if eff_tier <= 0:
            return 500
        req_churu = REBIRTH_MILESTONES[eff_tier - 1]["req_churu"]
        return max(500, int(req_churu * 0.05))

    def roll_daily_attendance_bonuses(self, streak):
        d = self.data
        roll = random.random() * 100.0
        mins = 3
        for threshold, m in DAILY_CHURU_MINUTES:
            if roll < threshold:
                mins = m
                break

        base_daily = max(mins * 50, int(d.cps * mins * 60))
        daily_churu = round(
            base_daily * (1.0 + d.get_skill_effect("ga_daily_boost")), 2)
        d._add_churu(daily_churu)
        d.stats["total_churu"] = round(d.stats["total_churu"] + daily_churu, 2)

        corp_state = None
        gacha_state = None

        if streak > 0 and streak % 10 == 0:
            corp_state = d._grant_special_ticket("corp")
        elif streak > 0 and streak % 5 == 0:
            gacha_state = d._grant_special_ticket("gacha")
        else:
            if random.random() < SPECIAL_TICKET_CHANCE:
                corp_state = d._grant_special_ticket("corp")
            if random.random() < SPECIAL_TICKET_CHANCE:
                gacha_state = d._grant_special_ticket("gacha")

        got_vault_key = False
        normal = d.modes["normal"]  # 출석 보너스 열쇠는 출석 시점 모드와 상관없이 항상 노말(집) 열쇠
        if normal.vault_keys < MAX_VAULT_KEYS and random.random() < 0.15:
            normal.vault_keys += 1
            got_vault_key = True

        return {
            "daily_churu": daily_churu,
            "daily_mins": mins,
            "corp_state": corp_state,
            "gacha_state": gacha_state,
            "got_vault_key": got_vault_key,
        }

    def recover_streak_with_leave(self, prev_streak, is_today_weekday):
        d = self.data
        cost = self.get_leave_ticket_cost()
        if d.churu < cost:
            return "insufficient"

        d.churu -= cost
        new_streak = prev_streak + 1
        d.stats["attendance_streak"] = new_streak

        earned_leave = False
        if is_today_weekday:
            d.weekday_attend_count += 1
            if d.weekday_attend_count >= WEEKDAY_LEAVE_STEP:
                d.weekday_attend_count = 0
                if d.leave_tickets < MAX_LEAVE_TICKETS:
                    d.leave_tickets += 1
                    earned_leave = True

        daily_bonus = self.roll_daily_attendance_bonuses(new_streak)
        d.save_game()
        return {"status": "earned" if earned_leave else "success", **daily_bonus}

    def claim_main_entry_rewards(self):
        d = self.data
        result = {
            "offline": None,
            "attend_streak": None,
            "used_leaves": 0,
            "earned_leave": False,
            "broken_streak": 0,
            "daily_bonus": None,
        }

        if d.pending_offline_reward and d.pending_offline_reward["churu"] > 0:
            reward = d.pending_offline_reward
            d._add_churu(reward["churu"])
            d.stats["total_churu"] = round(
                d.stats["total_churu"] + reward["churu"], 2)
            result["offline"] = reward
            d.pending_offline_reward = None

        today = date.today()
        today_str = today.isoformat()
        is_today_weekday = (today.weekday() < 5)

        if d.last_attend_date != today_str:
            streak_broken = False

            if not d.last_attend_date:
                d.stats["attendance_streak"] = 1
            else:
                try:
                    last_dt = date.fromisoformat(d.last_attend_date)
                except ValueError:
                    last_dt = today - timedelta(days=1)

                gap_days = (today - last_dt).days
                if gap_days <= 0:
                    d.stats["attendance_streak"] = max(
                        1, d.stats.get("attendance_streak", 1))
                elif gap_days == 1:
                    d.stats["attendance_streak"] = d.stats.get(
                        "attendance_streak", 0) + 1
                else:
                    missed_weekdays = 0
                    check_dt = last_dt + timedelta(days=1)
                    while check_dt < today:
                        if check_dt.weekday() < 5:
                            missed_weekdays += 1
                        check_dt += timedelta(days=1)

                    if missed_weekdays == 0:
                        d.stats["attendance_streak"] = d.stats.get(
                            "attendance_streak", 0) + 1
                    elif d.leave_tickets >= missed_weekdays:
                        d.leave_tickets -= missed_weekdays
                        d.stats["leave_used_count"] = (
                            d.stats.get("leave_used_count", 0) +
                            missed_weekdays
                        )
                        result["used_leaves"] = missed_weekdays
                        d.stats["attendance_streak"] = d.stats.get(
                            "attendance_streak", 0) + 1
                    else:
                        prev_streak = d.stats.get("attendance_streak", 0)
                        if prev_streak >= 1:
                            result["broken_streak"] = prev_streak
                        streak_broken = True
                        d.stats["attendance_streak"] = 1
                        d.weekday_attend_count = 0

            if not streak_broken:
                if is_today_weekday:
                    d.weekday_attend_count += 1
                    if d.weekday_attend_count >= WEEKDAY_LEAVE_STEP:
                        d.weekday_attend_count = 0
                        if d.leave_tickets < MAX_LEAVE_TICKETS:
                            d.leave_tickets += 1
                            result["earned_leave"] = True
                result["daily_bonus"] = self.roll_daily_attendance_bonuses(
                    d.stats["attendance_streak"]
                )

            d.last_attend_date = today_str
            result["attend_streak"] = d.stats["attendance_streak"]

        if result["offline"] or result["attend_streak"]:
            d.save_game()
        return result
