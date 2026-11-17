# core/game_data.py
import os
import sys
import math
from config import (
    STYLE_CATALOG,
    ACHIEVEMENTS,
    REBIRTH_MILESTONES,
    INITIAL_CATS,
    INITIAL_UPGRADES,
    CAT_MILESTONE_STEP,
    MAX_CHURU,
    CLICK_UPG_MILESTONES,
    CLICK_SYNERGY_STEP,
    CLICK_SYNERGY_BONUS,
    INITIAL_LEAVE_TICKETS,
)
from core.save_manager import SaveManager
from core.gacha_system import GachaSystem
from core.attendance_system import AttendanceSystem


def format_number(n):
    try:
        n = round(float(n), 3)
    except (ValueError, TypeError):
        return str(n)

    if n < 1000:
        return f"{int(n)}" if n.is_integer() else f"{n:.3f}".rstrip('0').rstrip('.')

    units = ['', 'K', 'M', 'B', 'T']
    unit_index = 0

    while n >= 1000 and unit_index < len(units) - 1:
        n /= 1000.0
        unit_index += 1

    return f"{int(n)}{units[unit_index]}" if n.is_integer() else f"{n:.3f}{units[unit_index]}"


class GameData:
    def __init__(self):
        if getattr(sys, 'frozen', False):
            self.base_path = os.path.dirname(sys.executable)
        else:
            # core/ 폴더의 상위(프로젝트 루트)를 세이브 기준 경로로 설정
            self.base_path = os.path.dirname(
                os.path.dirname(os.path.abspath(__file__)))

        self.saver = SaveManager(self)
        self.gacha = GachaSystem(self)
        self.attendance = AttendanceSystem(self)

        self.init_data()
        self.load_game()

    def init_data(self):
        self.cat_name = "밤티냥이"
        self.cat_style = {
            "fur": "cheese",
            "pattern": "none",
            "eye": "brown",
            "eye_shape": "normal",
            "blush": True,
            "hat": "none",
            "eyewear": "none",
            "neck": "none",
            "mouth": "none",
            "sticker": "none",
        }
        self.unlocked_achievements = set()
        self.unseen_achievements = []
        self.stats = {
            "pet_count": 0,
            "gacha_allin_jackpot": 0,
            "gacha_lose_streak": 0,
            "gacha_lose_streak_max": 0,
            "gacha_total_lost": 0.0,
            "stealth_count": 0,
            "stealth_seconds": 0,
            "rebirth_count": 0,
            "total_churu": 0.0,
            "boutique_bought": 0,
            "cat_cheese_count": 0,
            "cat_samsek_count": 0,
            "cat_black_count": 0,
            "cat_total_count": 0,
            "click_upg_level": 0,
            "overtime_level": 0,
            "feeder_level": 0,
            "bail_paid_count": 0,
            "bankrupt_count": 0,
            "demoted_count": 0,
            "renamed_count": 0,
            "stealth_buy_count": 0,
            "attendance_streak": 0,
            "leave_used_count": 0,
        }
        self.unlocked_styles = {
            cat: [item for item, (_, price, _) in items.items() if price == 0]
            for cat, items in STYLE_CATALOG.items()
        }

        self.churu = 0.0
        self.cps = 0
        self.click_power = 1
        self.is_stealth = False
        self.is_hidden = False

        self.pending_offline_reward = None
        self.last_attend_date = ""
        self.leave_tickets = INITIAL_LEAVE_TICKETS
        self.weekday_attend_count = 0

        self.corp_cards = 0
        self.temp_corp_cards = 0
        self.bonus_gacha_tickets = 0
        self.temp_bonus_gacha_tickets = 0

        self.rebirth_tier = 0
        self.total_rebirth_bonus = 0.0
        self.is_cursed = False

        self.cats = {
            key: {
                **cfg,
                "count": 0,
                "cost": cfg["base_cost"],
                "cost_ten": cfg["base_cost"],
            }
            for key, cfg in INITIAL_CATS.items()
        }

        self.upgrades = {
            key: {
                **cfg,
                "level": 0,
                "cost": cfg["base_cost"],
            }
            for key, cfg in INITIAL_UPGRADES.items()
        }

        self.calculate_costs_and_stats()
    # ─────────────────────────────────────────
    #  효율 및 만렙 계산 API
    # ─────────────────────────────────────────

    def is_upgrade_maxed(self, key):
        upg = self.upgrades.get(key)
        if not upg:
            return False
        max_lvl = upg.get("max_level")
        return max_lvl is not None and upg["level"] >= max_lvl

    def get_achievement_stat_bonuses(self):
        bonuses = {"prod": 0.0, "click": 0.0, "stealth": 0.0,
                   "tray": 0.0, "gacha": 0.0, "offline": 0.0}
        for ach in ACHIEVEMENTS:
            if ach["id"] in self.unlocked_achievements:
                rew = ach["reward"]
                if len(rew) >= 3 and rew[0] == "stat_bonus":
                    bonuses[rew[1]] = round(
                        bonuses.get(rew[1], 0.0) + rew[2], 4)
        return bonuses

    def get_offline_efficiency(self):
        base_eff = self.get_tray_efficiency() * 0.5
        ach_bonus = self.get_achievement_stat_bonuses()["offline"]
        return round(base_eff + ach_bonus, 4)

    def get_stealth_efficiency(self):
        lvl = self.upgrades["overtime"]["level"]
        raw = 0.10 + (lvl * 0.02) + ((lvl // 10) * 0.10)
        ach_bonus = self.get_achievement_stat_bonuses()["stealth"]
        return round(min(1.0, raw) + ach_bonus, 4)

    def get_tray_efficiency(self):
        lvl = self.upgrades["feeder"]["level"]
        raw = 0.10 + (lvl * 0.03) + ((lvl // 10) * 0.15)
        ach_bonus = self.get_achievement_stat_bonuses()["tray"]
        return round(min(1.0, raw) + ach_bonus, 4)

    def get_catnip_bonus_pct(self):
        lvl = self.upgrades["catnip"]["level"]
        return (lvl * 5) + ((lvl // 5) * 20)

    # ─────────────────────────────────────────
    #  통계 동기화, 업적 및 꾸미기 스타일
    # ─────────────────────────────────────────
    def sync_static_stats(self):
        self.stats["boutique_bought"] = sum(
            1 for cat, items in self.unlocked_styles.items()
            for item in items if self.get_style_info(cat, item)[0] > 0
        )
        self.stats["cat_cheese_count"] = self.cats["cheese"]["count"]
        self.stats["cat_samsek_count"] = self.cats["samsek"]["count"]
        self.stats["cat_black_count"] = self.cats["black"]["count"]
        self.stats["cat_total_count"] = sum(
            c["count"] for c in self.cats.values())
        self.stats["click_upg_level"] = (
            self.upgrades["glove"]["level"] + self.upgrades["massage"]["level"]
        )
        self.stats["overtime_level"] = self.upgrades["overtime"]["level"]
        self.stats["feeder_level"] = self.upgrades["feeder"]["level"]
        if self.cat_name != "밤티냥이":
            self.stats["renamed_count"] = max(
                1, self.stats.get("renamed_count", 0))

    def evaluate_achievements(self):
        newly = []
        for ach in ACHIEVEMENTS:
            if ach["id"] not in self.unlocked_achievements and self.stats.get(ach["stat"], 0) >= ach["goal"]:
                self.unlocked_achievements.add(ach["id"])
                newly.append(ach)

        if newly:
            for ach in newly:
                if ach["id"] not in self.unseen_achievements:
                    self.unseen_achievements.append(ach["id"])
                rew = ach["reward"]
                if len(rew) == 2:
                    slot, item_key = rew
                    self.unlocked_styles.setdefault(slot, [])
                    if item_key not in self.unlocked_styles[slot]:
                        self.unlocked_styles[slot].append(item_key)
            self.sync_static_stats()
            self.calculate_costs_and_stats()
            self.save_game()
        return newly

    def get_style_collection_bonus(self):
        owned_count = 0
        total_bonus = 0.0
        for cat, items in self.unlocked_styles.items():
            for item in items:
                price, bonus = self.get_style_info(cat, item)
                if price > 0 or price == -1:
                    owned_count += 1
                    total_bonus += bonus
        return owned_count, round(total_bonus, 4)

    def get_style_info(self, category, item_key):
        entry = STYLE_CATALOG.get(category, {}).get(item_key)
        if not entry:
            return (0, 0.0)
        return (entry[1], entry[2])

    def apply_outfit_bundle(self, target_style):
        unowned_items = []
        total_cost = 0

        for cat, item_key in target_style.items():
            if cat == "blush":
                continue
            unlocked = self.unlocked_styles.setdefault(cat, [])
            if item_key not in unlocked:
                price, _ = self.get_style_info(cat, item_key)
                if price < 0:
                    return "locked_hidden"
                unowned_items.append((cat, item_key))
                total_cost += price

        if unowned_items:
            if self.churu < total_cost:
                return "insufficient"
            self.churu -= total_cost
            for cat, item_key in unowned_items:
                self.unlocked_styles[cat].append(item_key)

        self.cat_style.update(target_style)
        self.sync_static_stats()
        self.calculate_costs_and_stats()
        self.save_game()
        return "purchased" if unowned_items else "equipped"

    # ─────────────────────────────────────────
    #  환생 및 생산량·비용 계산
    # ─────────────────────────────────────────
    def get_effective_rebirth_tier(self):
        if self.is_cursed and self.rebirth_tier > 0:
            return max(0, self.rebirth_tier - 1)
        return self.rebirth_tier

    def get_cat_milestone_info(self, count):
        tier = count // CAT_MILESTONE_STEP
        if tier == 0:
            multiplier = 1
        else:
            raw_mult = (1.15 ** tier) * (1.0 + 0.5 * math.log(tier + 1))
            multiplier = round(raw_mult, 2)
            if multiplier.is_integer():
                multiplier = int(multiplier)

        next_target = (tier + 1) * CAT_MILESTONE_STEP
        return multiplier, next_target

    def get_click_upg_milestone_info(self, level):
        multiplier = 1
        next_target = None
        next_mult = None
        for req_lvl, mult in CLICK_UPG_MILESTONES:
            if level >= req_lvl:
                multiplier = mult
            else:
                next_target = req_lvl
                next_mult = mult
                break

        return multiplier, next_target, next_mult

    def get_cat_real_unit_cps(self, key):
        cat = self.cats[key]
        mult, _ = self.get_cat_milestone_info(cat["count"])
        rebirth_mult = 1.0 + self.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach_prod_bonus = self.get_achievement_stat_bonuses()["prod"]
        catnip_mult = 1.0 + (self.get_catnip_bonus_pct() / 100.0)
        total_cps_mult = catnip_mult * rebirth_mult * \
            (1.0 + style_bonus + ach_prod_bonus)
        return int(cat["cps"] * mult * total_cps_mult)

    def get_click_upgrade_next_gain(self, key):
        upg = self.upgrades[key]
        cur_m, next_target, next_m_val = self.get_click_upg_milestone_info(
            upg["level"])
        next_m, _, _ = self.get_click_upg_milestone_info(upg["level"] + 1)

        gain_raw = ((upg["level"] + 1) * upg["power_add"] * next_m) - \
                   (upg["level"] * upg["power_add"] * cur_m)

        total_click_lvl = self.upgrades["glove"]["level"] + \
            self.upgrades["massage"]["level"]
        synergy_mult = 1.0 + \
            ((total_click_lvl // CLICK_SYNERGY_STEP) * CLICK_SYNERGY_BONUS)
        catnip_mult = 1.0 + (self.get_catnip_bonus_pct() / 100.0)
        rebirth_mult = 1.0 + self.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach_bonuses = self.get_achievement_stat_bonuses()

        total_click_mult = synergy_mult * catnip_mult * rebirth_mult * \
            (1.0 + style_bonus + ach_bonuses["prod"] + ach_bonuses["click"])

        real_gain = int(gain_raw * total_click_mult)
        return real_gain, cur_m, next_m, next_target, next_m_val

    def calculate_costs_and_stats(self):
        for cat in self.cats.values():
            cat["cost"] = int(cat["base_cost"] *
                              (cat["cost_multiplier"] ** cat["count"]))
            cat["cost_ten"] = sum(
                int(cat["base_cost"] *
                    (cat["cost_multiplier"] ** (cat["count"] + i)))
                for i in range(10)
            )

        for key, upg in self.upgrades.items():
            if key == "catnip":
                tier_jump = 3.5 ** (upg["level"] // 5)
                raw_cost = int(
                    upg["base_cost"] * (upg["cost_multiplier"] ** upg["level"]) * tier_jump)
            else:
                raw_cost = int(upg["base_cost"] *
                               (upg["cost_multiplier"] ** upg["level"]))
            upg["cost"] = min(MAX_CHURU, raw_cost)

        effective_tier = self.get_effective_rebirth_tier()
        if effective_tier > 0:
            self.total_rebirth_bonus = REBIRTH_MILESTONES[effective_tier - 1]["bonus"]
        else:
            self.total_rebirth_bonus = 0.0

        rebirth_multiplier = 1.0 + self.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach_bonuses = self.get_achievement_stat_bonuses()

        prod_multiplier = 1.0 + style_bonus + ach_bonuses["prod"]
        click_multiplier = 1.0 + style_bonus + \
            ach_bonuses["prod"] + ach_bonuses["click"]
        catnip_multiplier = 1.0 + (self.get_catnip_bonus_pct() / 100.0)

        base_cps = 0
        for c in self.cats.values():
            mult, _ = self.get_cat_milestone_info(c["count"])
            base_cps += c["count"] * c["cps"] * mult

        self.cps = int(base_cps * catnip_multiplier *
                       rebirth_multiplier * prod_multiplier)

        raw_upg_power = 0
        for key in ("glove", "massage"):
            u = self.upgrades[key]
            m_mult, _, _ = self.get_click_upg_milestone_info(u["level"])
            raw_upg_power += u["level"] * u.get("power_add", 0) * m_mult

        base_click_power = 1 + raw_upg_power
        total_click_lvl = self.upgrades["glove"]["level"] + \
            self.upgrades["massage"]["level"]
        synergy_mult = 1.0 + \
            ((total_click_lvl // CLICK_SYNERGY_STEP) * CLICK_SYNERGY_BONUS)

        self.click_power = int(
            base_click_power * synergy_mult * catnip_multiplier *
            rebirth_multiplier * click_multiplier
        )

    def check_next_rebirth_milestone(self):
        if self.is_cursed:
            return "cursed", None
        if self.rebirth_tier >= len(REBIRTH_MILESTONES):
            return "max_tier", None
        next_milestone = REBIRTH_MILESTONES[self.rebirth_tier]
        return (self.churu >= next_milestone["req_churu"]), next_milestone

    def execute_rebirth(self):
        can_rebirth, _ = self.check_next_rebirth_milestone()
        if can_rebirth in ("cursed", "max_tier"):
            return can_rebirth
        if not can_rebirth:
            return "insufficient_churu"

        self.rebirth_tier += 1
        self.stats["rebirth_count"] += 1

        self.churu = 0.0
        for cat in self.cats.values():
            cat["count"] = 0
        for upg in self.upgrades.values():
            if not upg.get("keep_on_rebirth", False):
                upg["level"] = 0

        self.sync_static_stats()
        self.calculate_costs_and_stats()
        self.save_game()
        return "success"

    # ─────────────────────────────────────────
    #  기본 플레이 액션 및 특별 티켓
    # ─────────────────────────────────────────
    def _add_churu(self, amount):
        if amount <= 0:
            return
        self.churu = min(float(MAX_CHURU), round(self.churu + amount, 2))

    def pat_cat(self):
        if self.is_stealth:
            return False
        self._add_churu(self.click_power)
        self.stats["total_churu"] = round(
            self.stats["total_churu"] + self.click_power, 2)
        self.stats["pet_count"] += 1
        return True

    def buy_cat(self, key):
        cat = self.cats[key]
        if self.churu >= cat["cost"]:
            self.churu -= cat["cost"]
            cat["count"] += 1
            self.sync_static_stats()
            self.calculate_costs_and_stats()
            return "success"
        return "insufficient"

    def buy_cat_ten(self, key):
        cat = self.cats[key]
        if self.churu >= cat["cost_ten"]:
            self.churu -= cat["cost_ten"]
            cat["count"] += 10
            self.sync_static_stats()
            self.calculate_costs_and_stats()
            return "success"
        return "insufficient"

    def buy_upgrade(self, key):
        upg = self.upgrades[key]
        if self.is_upgrade_maxed(key):
            return "max_level"
        if self.churu >= upg["cost"]:
            self.churu -= upg["cost"]
            upg["level"] += 1
            self.sync_static_stats()
            self.calculate_costs_and_stats()
            return "success"
        return "insufficient"

    def get_total_corp_cards(self):
        return self.corp_cards + self.temp_corp_cards

    def get_total_bonus_gacha(self):
        return self.bonus_gacha_tickets + self.temp_bonus_gacha_tickets

    def _grant_special_ticket(self, kind):
        if kind == "corp":
            if self.corp_cards < 1:
                self.corp_cards = 1
                return "permanent"
            self.temp_corp_cards += 1
            return "temp"
        else:
            if self.bonus_gacha_tickets < 1:
                self.bonus_gacha_tickets = 1
                return "permanent"
            self.temp_bonus_gacha_tickets += 1
            return "temp"

    def buy_upgrade_with_corp_card(self, key):
        upg = self.upgrades.get(key)
        if not upg or self.is_upgrade_maxed(key):
            return "max_level"
        if self.get_total_corp_cards() <= 0:
            return "no_card"

        if self.temp_corp_cards > 0:
            self.temp_corp_cards -= 1
        else:
            self.corp_cards -= 1

        upg["level"] += 1
        self.sync_static_stats()
        self.calculate_costs_and_stats()
        self.save_game()
        return "success"

    def produce_churu_tick(self):
        if self.cps <= 0:
            return

        if getattr(self, 'is_hidden', False):
            added = self.cps * self.get_tray_efficiency()
        elif self.is_stealth:
            added = (self.cps / 10.0) * self.get_stealth_efficiency()
        else:
            added = (self.cps / 10.0)

        self._add_churu(added)
        self.stats["total_churu"] = round(self.stats["total_churu"] + added, 2)

    # ─────────────────────────────────────────
    #  하위 시스템 위임 (기존 외부 인터페이스 100% 유지)
    # ─────────────────────────────────────────
    def get_bail_cost(self):
        return self.gacha.get_bail_cost()

    def pay_bail(self):
        return self.gacha.pay_bail()

    def start_gacha(self, bet_amount):
        return self.gacha.start_gacha(bet_amount)

    def start_bonus_gacha(self):
        return self.gacha.start_bonus_gacha()

    def resolve_gacha(self, bet_amount, bet_ratio):
        return self.gacha.resolve_gacha(bet_amount, bet_ratio)

    def get_leave_ticket_cost(self):
        return self.attendance.get_leave_ticket_cost()

    def _roll_daily_attendance_bonuses(self, streak):
        return self.attendance.roll_daily_attendance_bonuses(streak)

    def recover_streak_with_leave(self, prev_streak, is_today_weekday):
        return self.attendance.recover_streak_with_leave(prev_streak, is_today_weekday)

    def claim_main_entry_rewards(self):
        return self.attendance.claim_main_entry_rewards()

    def save_game(self, force_sync=False):
        self.saver.save_game(force_sync=force_sync)

    def load_game(self):
        self.saver.load_game()

    def reset_game(self):
        self.init_data()
        self.saver.delete_save_files()
