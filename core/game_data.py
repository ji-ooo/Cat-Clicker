# core/game_data.py
import math
import os
import random
import sys
import time
import uuid
from datetime import date
from config import (
    ACHIEVEMENTS,
    CAT_MILESTONE_STEP,
    CLICK_SYNERGY_BONUS,
    CLICK_SYNERGY_STEP,
    CLICK_UPG_MILESTONES,
    FIRST_GRADUATE_SP_REWARD,
    INITIAL_CATS,
    INITIAL_LEAVE_TICKETS,
    INITIAL_UPGRADES,
    MAX_CHURU,
    NORMAL_MAX_CHURU,
    HARD_MAX_CHURU,
    NORMAL_MAX_TIER,
    HARD_INCOME_MULT,
    HARD_MISSION_SLOT_MULT,
    INACTIVE_MODE_EFF,
    KEY_OVERFLOW_REFUND_RATIO,
    LEGACY_SKILL_COSTS,
    REBIRTH_MILESTONES,
    SKILL_NODE_MAP,
    STYLE_CATALOG,
)
from core.attendance_system import AttendanceSystem
from core.gacha_system import GachaSystem
from core.mission_system import (
    AGENT_RANKS,
    APPRAISAL_SUCCESS_RATES,
    CRATE_TIERS,
    RELIC_FAIL_CONSOLATION,
    RELIC_UPGRADE_RATES,
    FUR_AGENT_SPECIALTIES,
    MAX_CONCURRENT_MISSIONS,
    MAX_VAULT_KEYS,
    SECRET_RELICS,
    evaluate_agent_traits,
    generate_mission_board,
    preview_squad_synergy,
    resolve_mission_reward,
)
from core.save_manager import SaveManager
from core.vault_system import (
    VAULT_TIERS,
    evaluate_vault_guess,
    execute_agent_hack_skill,
    generate_vault_clues,
    roll_vault_crate,
)


# ==========================================
# 1. 공용 유틸리티 & 모드별 상태 컨테이너
# ==========================================
def format_number(n):
    try:
        n = round(float(n), 3)
    except (ValueError, TypeError):
        return str(n)

    if n < 1000:
        return f"{int(n)}" if n.is_integer() else f"{n:.3f}".rstrip('0').rstrip('.')

    units = ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi', 'Sx', 'Sp', 'Oc', 'No', 'Dc']
    unit_index = 0
    while n >= 1000 and unit_index < len(units) - 1:
        n /= 1000.0
        unit_index += 1
    # 큰 수는 나눗셈 오차로 999.9999…가 될 수 있어 소수 셋째 자리로 정리 후 단위 올림
    n = round(n, 3)
    if n >= 1000 and unit_index < len(units) - 1:
        n = round(n / 1000.0, 3)
        unit_index += 1

    return f"{int(n)}{units[unit_index]}" if n.is_integer() else f"{n:.3f}{units[unit_index]}"


class ModeState:
    """노말 모드(집)와 하드 모드(말랑 비밀 아지트) 각각의 독립 진행 상태"""

    def __init__(self, mode_name="normal"):
        self.mode_name = mode_name
        # 금고 열쇠는 모드별로 따로 보관 (졸업·밸런스 초기화(reset)에도 유지되도록 reset 밖에 둠)
        self.vault_keys = 0
        self.core_keys = 0
        self.reset()

    def reset(self):
        self.cat_name = "밤티냥이" if self.mode_name == "normal" else "아지트 요원"
        self.cat_style = {
            "set": "none",
            "fur": "cheese", "pattern": "none", "eye": "brown",
            "eye_shape": "normal", "blush": True, "hat": "none",
            "eyewear": "none", "neck": "none", "mouth": "none", "sticker": "none",
        }
        self.churu = 0.0
        self.cps = 0
        self.click_power = 1
        self.rebirth_tier = 0
        self.total_rebirth_bonus = 0.0
        self.is_cursed = False

        self.cats = {
            key: {**cfg, "count": 0,
                  "cost": cfg["base_cost"], "cost_ten": cfg["base_cost"]}
            for key, cfg in INITIAL_CATS.items()
        }
        self.upgrades = {
            key: {**cfg, "level": 0, "cost": cfg["base_cost"]}
            for key, cfg in INITIAL_UPGRADES.items()
        }

# ==========================================
# 2. 메인 게임 데이터 & 활성 모드 투명 위임
# ==========================================


class GameData:
    def __init__(self):
        if getattr(sys, 'frozen', False):
            self.base_path = os.path.dirname(sys.executable)
        else:
            self.base_path = os.path.dirname(
                os.path.dirname(os.path.abspath(__file__)))

        self.saver = SaveManager(self)
        self.gacha = GachaSystem(self)
        self.attendance = AttendanceSystem(self)

        self.init_data()
        self.load_game()

    def init_data(self):
        self.active_mode = "normal"
        self.modes = {"normal": ModeState("normal"), "hard": ModeState("hard")}
        self.graduates = []
        self.hard_leader_id = None
        self.deployed_slots = {"cheese": None, "samsek": None, "black": None}
        self.active_missions = []
        self.mission_board = generate_mission_board(4)

        self.mystery_crates = {"normal": 0, "rare": 0, "legend": 0}
        self.relics = {}
        self.appraisal_session = None
        self.vault_session = None

        self.skill_points = 0
        self.skill_levels = {sk_id: 0 for sk_id in SKILL_NODE_MAP}
        self.claimed_rebirth_sp_tiers = []
        # 하드 밸런스 패치(v2) 1회 초기화 적용 여부. 새 게임은 적용할 게 없으므로 True
        self.hard_balance_v2_applied = True
        self.hard_reset_notice = False
        # 스킬 개편(레벨별 비용·효과) 1회 전액 환급 적용 여부. 새 게임은 True
        self.skill_rework_v1_applied = True
        self.skill_rework_refund = 0
        # 화면 전환 연출(졸업 지직 연출, 아지트 입장/귀가 연출) 표시 여부
        self.transition_fx_enabled = True
        self.first_graduate_sp_claimed = False

        self.unlocked_achievements = set()
        self.unseen_achievements = []
        self.stats = {
            "pet_count": 0, "gacha_allin_jackpot": 0, "gacha_lose_streak": 0,
            "gacha_lose_streak_max": 0, "gacha_total_lost": 0.0, "stealth_count": 0,
            "stealth_seconds": 0, "rebirth_count": 0, "total_churu": 0.0,
            "boutique_bought": 0, "cat_cheese_count": 0, "cat_samsek_count": 0,
            "cat_black_count": 0, "cat_total_count": 0, "click_upg_level": 0,
            "overtime_level": 0, "feeder_level": 0, "catnip_level": 0,
            "bail_paid_count": 0, "allin_lose_count": 0, "demoted_count": 0,
            "renamed_count": 0, "stealth_buy_count": 0, "attendance_streak": 0,
            "leave_used_count": 0, "graduate_count": 0,
            "vault_cracked": 0, "vault_genius": 0, "core_no_skill_cracked": 0,
            "vault_failed": 0, "missions_completed": 0, "rainbow_squad_done": 0,
            "twin_squad_done": 0, "hard_total_churu": 0.0, "mode_switch_count": 0,
            "total_sp_earned": 0, "crate_appraised": 0, "relics_discovered": 0,
            "relic_max_lv": 0, "skill_reset_count": 0, "stealth_typing_count": 0,
        }

        self.unlocked_styles = {
            cat: [item for item, (_, price, _) in items.items() if price == 0]
            for cat, items in STYLE_CATALOG.items()
        }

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

        self.calculate_costs_and_stats("normal")
        self.calculate_costs_and_stats("hard")

    @property
    def current(self) -> ModeState:
        return self.modes[self.active_mode]

    @property
    def cat_name(self): return self.current.cat_name
    @cat_name.setter
    def cat_name(self, val): self.current.cat_name = val

    @property
    def cat_style(self): return self.current.cat_style
    @cat_style.setter
    def cat_style(self, val): self.current.cat_style = val

    @property
    def churu(self): return self.current.churu
    @churu.setter
    def churu(self, val): self.current.churu = val

    @property
    def cps(self): return self.current.cps
    @cps.setter
    def cps(self, val): self.current.cps = val

    @property
    def click_power(self): return self.current.click_power
    @click_power.setter
    def click_power(self, val): self.current.click_power = val

    @property
    def rebirth_tier(self): return self.current.rebirth_tier
    @rebirth_tier.setter
    def rebirth_tier(self, val): self.current.rebirth_tier = val

    @property
    def total_rebirth_bonus(self): return self.current.total_rebirth_bonus
    @total_rebirth_bonus.setter
    def total_rebirth_bonus(self, val): self.current.total_rebirth_bonus = val

    @property
    def is_cursed(self): return self.current.is_cursed
    @is_cursed.setter
    def is_cursed(self, val): self.current.is_cursed = val

    @property
    def cats(self): return self.current.cats
    @property
    def upgrades(self): return self.current.upgrades

    def switch_mode(self, target_mode=None):
        if target_mode is None:
            target_mode = "hard" if self.active_mode == "normal" else "normal"
        if target_mode not in self.modes or (target_mode == "hard" and not self.graduates):
            return False
        if self.active_mode != target_mode:
            self.stats["mode_switch_count"] = self.stats.get(
                "mode_switch_count", 0) + 1
        self.active_mode = target_mode
        self.calculate_costs_and_stats(self.active_mode)
        return True

    # ==========================================
    # 3. 경제 · 효율 · 스탯 연산 엔진
    # ==========================================

    def _add_churu(self, amount, mode=None):
        if amount <= 0:
            return
        m = mode or self.active_mode
        st = self.modes[m]
        st.churu = min(float(self.get_max_churu(m)), round(st.churu + amount, 2))

    def get_max_churu(self, mode=None):
        """보유 츄르 상한: 노말 1000T(1Qa), 하드 1Dc"""
        return NORMAL_MAX_CHURU if (mode or self.active_mode) == "normal" else HARD_MAX_CHURU

    def get_effective_rebirth_tier(self, mode=None):
        st = self.modes[mode or self.active_mode]
        return max(0, st.rebirth_tier - 1) if (st.is_cursed and st.rebirth_tier > 0) else st.rebirth_tier

    def get_offline_efficiency(self, mode=None):
        base_eff = self.get_tray_efficiency(mode) * 0.5
        return round(base_eff + self.get_achievement_stat_bonuses()["offline"] + self.get_relic_bonuses()["offline"], 4)

    def get_stealth_efficiency(self, mode=None):
        st = self.modes[mode or self.active_mode]
        lvl = st.upgrades["overtime"]["level"]
        raw = 0.10 + (lvl * 0.02) + ((lvl // 10) * 0.10)
        return round(min(1.0, raw) + self.get_achievement_stat_bonuses()["stealth"] + self.get_relic_bonuses()["stealth"], 4)

    def get_tray_efficiency(self, mode=None):
        st = self.modes[mode or self.active_mode]
        lvl = st.upgrades["feeder"]["level"]
        raw = 0.10 + (lvl * 0.03) + ((lvl // 10) * 0.15)
        return round(min(1.0, raw) + self.get_achievement_stat_bonuses()["tray"] + self.get_relic_bonuses()["stealth"], 4)

    def get_catnip_bonus_pct(self, mode=None):
        lvl = self.modes[mode or self.active_mode].upgrades["catnip"]["level"]
        return (lvl * 5) + ((lvl // 5) * 25)

    def get_cat_milestone_info(self, count):
        tier = count // CAT_MILESTONE_STEP
        if tier == 0:
            multiplier = 1
        else:
            raw_mult = (1.15 ** tier) * (1.0 + 0.65 * math.log(tier + 1))
            multiplier = round(raw_mult, 2)
            if multiplier.is_integer():
                multiplier = int(multiplier)
        return multiplier, (tier + 1) * CAT_MILESTONE_STEP

    def get_click_upg_milestone_info(self, level):
        multiplier, next_target, next_mult = 1, None, None
        for req_lvl, mult in CLICK_UPG_MILESTONES:
            if level >= req_lvl:
                multiplier = mult
            else:
                next_target, next_mult = req_lvl, mult
                break
        return multiplier, next_target, next_mult

    def get_cat_real_unit_cps(self, key, mode=None):
        m = mode or self.active_mode
        st = self.modes[m]
        cat = st.cats[key]
        mult, _ = self.get_cat_milestone_info(cat["count"])
        agent_mult = self._get_hard_slot_agent_mult(key, m)
        rebirth_mult = 1.0 + st.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach_prod = self.get_achievement_stat_bonuses()["prod"]
        rel_prod = self.get_relic_bonuses()["prod"]
        catnip_mult = 1.0 + (self.get_catnip_bonus_pct(m) / 100.0)
        skill_cps = 1.0 + self.get_skill_effect("st_overdrive")
        return int(cat["cps"] * mult * agent_mult * catnip_mult * rebirth_mult * (1.0 + style_bonus + ach_prod + rel_prod) * skill_cps)

    def get_click_upgrade_next_gain(self, key, mode=None):
        m = mode or self.active_mode
        st = self.modes[m]
        upg = st.upgrades[key]
        cur_m, next_target, next_m_val = self.get_click_upg_milestone_info(
            upg["level"])
        next_m, _, _ = self.get_click_upg_milestone_info(upg["level"] + 1)
        gain_raw = ((upg["level"] + 1) * upg["power_add"] *
                    next_m) - (upg["level"] * upg["power_add"] * cur_m)

        total_click_lvl = st.upgrades["glove"]["level"] + \
            st.upgrades["massage"]["level"]
        synergy_mult = 1.0 + \
            ((total_click_lvl // CLICK_SYNERGY_STEP) * CLICK_SYNERGY_BONUS)
        catnip_mult = 1.0 + (self.get_catnip_bonus_pct(m) / 100.0)
        rebirth_mult = 1.0 + st.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach = self.get_achievement_stat_bonuses()
        rel = self.get_relic_bonuses()
        skill_click = 1.0 + self.get_skill_effect("ac_power")

        total_mult = synergy_mult * catnip_mult * rebirth_mult * \
            (1.0 + style_bonus + ach["prod"] + ach["click"] +
             rel["prod"] + rel["click"]) * skill_click
        return int(gain_raw * total_mult), cur_m, next_m, next_target, next_m_val

    def calculate_costs_and_stats(self, mode=None):
        m = mode or self.active_mode
        st = self.modes[m]

        discount = max(0.5, 1.0 - self.get_skill_effect("ac_discount"))
        for cat in st.cats.values():
            cat["cost"] = max(1, int(cat["base_cost"] *
                              (cat["cost_multiplier"] ** cat["count"]) * discount))
            cat["cost_ten"] = sum(
                max(1, int(cat["base_cost"] *
                    (cat["cost_multiplier"] ** (cat["count"] + i)) * discount))
                for i in range(10)
            )

        for key, upg in st.upgrades.items():
            if key == "catnip":
                tier_jump = 3.2 ** (upg["level"] // 5)
                raw_cost = int(
                    upg["base_cost"] * (upg["cost_multiplier"] ** upg["level"]) * tier_jump)
            else:
                raw_cost = int(upg["base_cost"] *
                               (upg["cost_multiplier"] ** upg["level"]))
            upg["cost"] = min(self.get_max_churu(m), raw_cost)

        effective_tier = self.get_effective_rebirth_tier(m)
        st.total_rebirth_bonus = REBIRTH_MILESTONES[effective_tier -
                                                    1]["bonus"] if effective_tier > 0 else 0.0

        rebirth_mult = 1.0 + st.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach = self.get_achievement_stat_bonuses()
        rel = self.get_relic_bonuses()

        prod_mult = (1.0 + style_bonus + ach["prod"] + rel["prod"]) * (
            1.0 + self.get_skill_effect("st_overdrive"))
        click_mult = (1.0 + style_bonus + ach["prod"] + ach["click"] +
                      rel["prod"] + rel["click"]) * (1.0 + self.get_skill_effect("ac_power"))
        catnip_mult = 1.0 + (self.get_catnip_bonus_pct(m) / 100.0)

        base_cps = 0
        for k, c in st.cats.items():
            mult, _ = self.get_cat_milestone_info(c["count"])
            base_cps += c["count"] * c["cps"] * \
                mult * self._get_hard_slot_agent_mult(k, m)
        hard_mult = HARD_INCOME_MULT if m == "hard" else 1.0
        st.cps = int(base_cps * catnip_mult * rebirth_mult * prod_mult * hard_mult)

        raw_upg_power = sum(
            st.upgrades[k]["level"] * st.upgrades[k].get("power_add", 0)
            * self.get_click_upg_milestone_info(st.upgrades[k]["level"])[0]
            for k in ("glove", "massage")
        )
        total_click_lvl = st.upgrades["glove"]["level"] + \
            st.upgrades["massage"]["level"]
        synergy_mult = 1.0 + \
            ((total_click_lvl // CLICK_SYNERGY_STEP) * CLICK_SYNERGY_BONUS)
        st.click_power = max(1, int(
            (1 + raw_upg_power) * synergy_mult * catnip_mult * rebirth_mult * click_mult * hard_mult))

    # ==========================================
    # 4. 핵심 플레이 액션 (쓰다듬기 · 영입 · 강화 · 생산 · 환생)
    # ==========================================
    def produce_churu_tick(self):
        if getattr(self, "infinite_churu", False):
            self.churu = float(self.get_max_churu())
        
        is_bg_window = getattr(self, 'is_hidden', False)
        for mode_key, st in self.modes.items():
            if st.cps <= 0:
                continue
            if is_bg_window:
                added = st.cps * self.get_tray_efficiency(mode_key)
            elif self.is_stealth:
                added = (st.cps / 10.0) * self.get_stealth_efficiency(mode_key)
            elif mode_key == self.active_mode:
                added = (st.cps / 10.0)
            else:
                added = (st.cps / 10.0) * INACTIVE_MODE_EFF

            self._add_churu(added, mode_key)
            self.stats["total_churu"] = round(
                self.stats["total_churu"] + added, 2)
            if mode_key == "hard":
                self.stats["hard_total_churu"] = round(
                    self.stats.get("hard_total_churu", 0.0) + added, 2)

    def pat_cat(self):
        earned = float(self.click_power)
        cps_link = self.get_skill_effect("ac_cps_link")
        if cps_link > 0 and self.cps > 0:
            earned += self.cps * cps_link

        crit = self.get_skill_effect("ac_crit")
        if crit > 0 and random.random() < crit:
            earned *= 5.0

        if self.is_stealth:
            earned *= self.get_stealth_efficiency() * 0.33
            self.stats["stealth_typing_count"] = self.stats.get(
                "stealth_typing_count", 0) + 1

        earned = round(earned, 2)
        self._add_churu(earned)
        self.stats["total_churu"] = round(
            self.stats["total_churu"] + earned, 2)
        self.stats["pet_count"] += 1
        return True

    def is_hard_slot_unlocked(self, key):
        if self.active_mode != "hard":
            return True
        slot_order = ["cheese", "samsek", "black"]
        return key in slot_order and len(self.graduates) > slot_order.index(key)

    def is_upgrade_maxed(self, key, mode=None):
        upg = self.modes[mode or self.active_mode].upgrades.get(key)
        return bool(upg and upg.get("max_level") is not None and upg["level"] >= upg["max_level"])

    def is_hard_slot_idle(self, key):
        """하드모드에서 슬롯에 배치된 요원이 없으면 휴업 상태"""
        return self.active_mode == "hard" and not self.get_agent_by_id(self.deployed_slots.get(key))

    def buy_cat(self, key):
        if not self.is_hard_slot_unlocked(key):
            return "locked"
        if self.is_hard_slot_idle(key):
            return "no_agent"
        cat = self.cats[key]
        if self.churu >= cat["cost"]:
            self.churu -= cat["cost"]
            cat["count"] += 1
            self.sync_static_stats()
            self.calculate_costs_and_stats()
            return "success"
        return "insufficient"

    def buy_cat_ten(self, key):
        if not self.is_hard_slot_unlocked(key):
            return "locked"
        if self.is_hard_slot_idle(key):
            return "no_agent"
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

    def get_max_rebirth_tier(self, mode=None):
        """노말은 10단계(졸업)까지, 하드는 확장 단계 끝까지"""
        return NORMAL_MAX_TIER if (mode or self.active_mode) == "normal" else len(REBIRTH_MILESTONES)

    def check_next_rebirth_milestone(self):
        if self.is_cursed:
            return "cursed", None
        if self.rebirth_tier >= self.get_max_rebirth_tier():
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
        self._grant_rebirth_tier_sp_if_new(self.active_mode, self.rebirth_tier)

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
    # ==========================================
    # 5. 꾸미기 · 업적 · 공용 스킬 트리
    # ==========================================

    def get_style_info(self, category, item_key):
        entry = STYLE_CATALOG.get(category, {}).get(item_key)
        return (entry[1], entry[2]) if entry else (0, 0.0)

    def get_style_collection_bonus(self):
        owned_count, total_bonus = 0, 0.0
        for cat, items in self.unlocked_styles.items():
            for item in items:
                price, bonus = self.get_style_info(cat, item)
                if price > 0 or price == -1:
                    owned_count += 1
                    total_bonus += bonus
        return owned_count, round(total_bonus, 4)

    def apply_outfit_bundle(self, target_style):
        unowned_items, parts_cost = [], 0
        for cat, item_key in target_style.items():
            if cat == "blush":
                continue
            unlocked = self.unlocked_styles.setdefault(cat, [])
            if item_key not in unlocked:
                price, _ = self.get_style_info(cat, item_key)
                if price < 0:
                    return "locked_hidden"
                unowned_items.append((cat, item_key))
                parts_cost += price

        restyle_cost = 0
        leader = self.get_hard_leader() if self.active_mode == "hard" else None
        if leader is not None:
            has_style_diff = any(
                target_style.get(k) != leader["style"].get(k) for k in target_style
            )
            if has_style_diff:
                restyle_cost = self.get_agent_restyle_cost(leader)

        total_cost = parts_cost + restyle_cost
        if total_cost > 0 and self.churu < total_cost:
            return "insufficient"

        if total_cost > 0:
            self.churu -= total_cost
        for cat, item_key in unowned_items:
            self.unlocked_styles[cat].append(item_key)

        self.cat_style.update(target_style)

        if leader is not None:
            has_style_diff = any(
                target_style.get(k) != leader["style"].get(k) for k in target_style
            )
            if has_style_diff:
                leader["restyle_count"] = int(
                    leader.get("restyle_count", 0)) + 1
            leader["style"] = dict(self.cat_style)
            traits = evaluate_agent_traits(leader["style"])
            fur_bonus, spec_name, _ = self.get_fur_agent_info(traits["fur"])
            leader["fur"] = traits["fur"]
            leader["specialty"] = spec_name
            leader["outfit_bonus"] = fur_bonus

        self.sync_static_stats()
        self.calculate_costs_and_stats("normal")
        self.calculate_costs_and_stats("hard")
        self.save_game()
        return "purchased" if total_cost > 0 else "equipped"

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

    def sync_static_stats(self):
        st = self.current
        norm_st = self.modes["normal"]
        hard_st = self.modes["hard"]
        self.stats["boutique_bought"] = sum(
            1 for cat, items in self.unlocked_styles.items()
            for item in items if self.get_style_info(cat, item) != 0
        )
        # "N마리 보유" 업적은 최고 기록이 아니라 지금 보유 중인 마리 수로 진행도를 센다
        # (환생으로 고양이가 리셋되면 진행도도 같이 리셋, 이미 달성한 업적은 그대로 유지)
        self.stats["cat_cheese_count"] = norm_st.cats["cheese"]["count"]
        self.stats["cat_samsek_count"] = norm_st.cats["samsek"]["count"]
        self.stats["cat_black_count"] = norm_st.cats["black"]["count"]
        self.stats["cat_total_count"] = sum(
            c["count"] for c in norm_st.cats.values())
        self.stats["click_upg_level"] = max(self.stats.get(
            "click_upg_level", 0), st.upgrades["glove"]["level"] + st.upgrades["massage"]["level"])
        self.stats["overtime_level"] = max(self.stats.get(
            "overtime_level", 0), st.upgrades["overtime"]["level"])
        self.stats["feeder_level"] = max(self.stats.get(
            "feeder_level", 0), st.upgrades["feeder"]["level"])
        self.stats["catnip_level"] = max(self.stats.get(
            "catnip_level", 0), norm_st.upgrades["catnip"]["level"], hard_st.upgrades["catnip"]["level"])
        self.stats["graduate_count"] = max(self.stats.get(
            "graduate_count", 0), len(self.graduates))
        self.stats["total_sp_earned"] = max(self.stats.get(
            "total_sp_earned", 0), self.skill_points + self.get_total_spent_sp())
        self.stats["relics_discovered"] = max(
            self.stats.get("relics_discovered", 0), len(self.relics))
        self.stats["relic_max_lv"] = max(self.stats.get("relic_max_lv", 0), sum(
            1 for lv in self.relics.values() if lv >= 5))
        self.stats["hard_total_churu"] = max(
            self.stats.get("hard_total_churu", 0.0), hard_st.churu)
        if st.cat_name not in ("밤티냥이", "아지트 요원"):
            self.stats["renamed_count"] = max(
                1, self.stats.get("renamed_count", 0))

    def evaluate_achievements(self):
        newly = [
            ach for ach in ACHIEVEMENTS
            if ach["id"] not in self.unlocked_achievements and self.stats.get(ach["stat"], 0) >= ach["goal"]
        ]
        if newly:
            for ach in newly:
                self.unlocked_achievements.add(ach["id"])
                if ach["id"] not in self.unseen_achievements:
                    self.unseen_achievements.append(ach["id"])
                if len(ach["reward"]) == 2:
                    slot, item_key = ach["reward"]
                    if item_key not in self.unlocked_styles.setdefault(slot, []):
                        self.unlocked_styles[slot].append(item_key)
            self.sync_static_stats()
            self.calculate_costs_and_stats("normal")
            self.calculate_costs_and_stats("hard")
            self.save_game()
        return newly

    def get_skill_level(self, skill_id):
        return self.skill_levels.get(skill_id, 0)

    def get_skill_effect(self, skill_id, level=None):
        """레벨별 누적 효과 (values 표). level을 주면 그 레벨 기준 값"""
        sk = SKILL_NODE_MAP.get(skill_id)
        if not sk:
            return 0.0
        lv = self.get_skill_level(skill_id) if level is None else level
        lv = max(0, min(lv, sk["max_lv"]))
        return sk["values"][lv - 1] if lv > 0 else 0.0

    def get_skill_next_cost(self, skill_id):
        """다음 레벨에 필요한 SP. 최고 레벨이면 None"""
        sk = SKILL_NODE_MAP.get(skill_id)
        if not sk:
            return None
        lv = self.get_skill_level(skill_id)
        return sk["costs"][lv] if lv < sk["max_lv"] else None

    def get_total_spent_sp(self):
        return sum(sum(SKILL_NODE_MAP[sk_id]["costs"][:lv]) for sk_id, lv in self.skill_levels.items() if lv > 0 and sk_id in SKILL_NODE_MAP)

    def apply_skill_rework_refund(self, saved_levels):
        """개편 전 세이브: 예전 비용 기준으로 투자한 SP를 전부 돌려주고 레벨을 0으로"""
        refund = 0
        if isinstance(saved_levels, dict):
            for sk_id, lv in saved_levels.items():
                try:
                    refund += LEGACY_SKILL_COSTS.get(sk_id, 0) * max(0, int(lv))
                except (TypeError, ValueError):
                    pass
        for sk_id in self.skill_levels:
            self.skill_levels[sk_id] = 0
        self.skill_points += refund
        self.skill_rework_v1_applied = True
        self.skill_rework_refund = refund

    def get_mission_speed_bonus(self):
        """작전 시간 단축 합계 (유물 + 신속 파견 스킬)"""
        return round(self.get_relic_bonuses()["mission_speed"] + self.get_skill_effect("sy_fast_dispatch"), 4)

    def get_relic_upgrade_rate(self, prev_lv):
        """유물 Lv.prev_lv → prev_lv+1 강화 성공률 (유물 연구소 스킬 포함)"""
        base = RELIC_UPGRADE_RATES.get(prev_lv, 0.0)
        return min(1.0, round(base + self.get_skill_effect("sy_relic_lab"), 4))

    def can_upgrade_skill(self, skill_id):
        sk = SKILL_NODE_MAP.get(skill_id)
        if not sk:
            return False, "invalid"
        if self.get_skill_level(skill_id) >= sk["max_lv"]:
            return False, "max_lv"
        if sk.get("req") and self.get_skill_level(sk["req"][0]) < sk["req"][1]:
            return False, "req_locked"
        if self.skill_points < sk["costs"][self.get_skill_level(skill_id)]:
            return False, "no_sp"
        return True, "ok"

    def upgrade_skill(self, skill_id):
        ok, reason = self.can_upgrade_skill(skill_id)
        if not ok:
            return reason
        self.skill_points -= self.get_skill_next_cost(skill_id)
        self.skill_levels[skill_id] = self.get_skill_level(skill_id) + 1
        self.calculate_costs_and_stats("normal")
        self.calculate_costs_and_stats("hard")
        self.save_game()
        return "success"

    def reset_skills(self):
        refund = self.get_total_spent_sp()
        if refund <= 0:
            return 0
        for sk_id in self.skill_levels:
            self.skill_levels[sk_id] = 0
        self.skill_points += refund
        self.stats["skill_reset_count"] = self.stats.get(
            "skill_reset_count", 0) + 1
        self.calculate_costs_and_stats("normal")
        self.calculate_costs_and_stats("hard")
        self.save_game()
        return refund

    def _grant_rebirth_tier_sp_if_new(self, mode, tier):
        token = f"{mode}:{tier}"
        if tier > 0 and token not in self.claimed_rebirth_sp_tiers:
            self.claimed_rebirth_sp_tiers.append(token)
            self.skill_points += 1
            return 1
        return 0

    # ==========================================
    # 6. 말랑 비밀 아지트 (졸업 · 파견 · 감정 · 유물 · 금고)
    # ==========================================
    def get_fur_agent_info(self, fur_key):
        _, fur_bonus = self.get_style_info("fur", fur_key)
        _, spec_name, spec_desc = FUR_AGENT_SPECIALTIES.get(
            fur_key, (0.10, "🤝 사교", "협상/보급 작전 보상 +10%"))
        return fur_bonus, spec_name, spec_desc

    def can_graduate_normal(self):
        return self.active_mode == "normal" and not self.is_cursed and self.rebirth_tier >= NORMAL_MAX_TIER

    def get_agent_by_id(self, agent_id):
        return next((ag for ag in self.graduates if ag.get("id") == agent_id), None) if agent_id else None

    def get_hard_leader(self):
        if not self.graduates:
            self.hard_leader_id = None
            return None
        ag = self.get_agent_by_id(self.hard_leader_id)
        if not ag:
            ag = self.graduates[0]
            self.hard_leader_id = ag["id"]
        return ag

    # 금고 열쇠는 모드별 보관. 기존 코드가 data.vault_keys / data.core_keys로 쓰던 것은
    # 지금 모드의 열쇠를 가리키도록 속성으로 연결 (열쇠 가격·보상이 모드별로 달라서
    # 하드에서 싸게 사서 노말에서 쓰는 식의 차익을 막기 위함)
    @property
    def vault_keys(self):
        return self.modes[self.active_mode].vault_keys

    @vault_keys.setter
    def vault_keys(self, value):
        self.modes[self.active_mode].vault_keys = int(value)

    @property
    def core_keys(self):
        return self.modes[self.active_mode].core_keys

    @core_keys.setter
    def core_keys(self, value):
        self.modes[self.active_mode].core_keys = int(value)

    def apply_hard_balance_reset(self):
        """하드 밸런스 패치 전 진행을 한 번만 정리한다.
        초기화: 하드 진행(츄르·슬롯 레벨·업그레이드·하드 환생 단계·위약금) + 작전 진행(파견·의뢰판·밀수 상자·감정)
        유지: 졸업 요원·현장 배치·대표 요원, 유물, 금고 열쇠, 스킬·SP, 하드 외형"""
        hard = self.modes["hard"]
        keep_name, keep_style = hard.cat_name, dict(hard.cat_style)
        hard.reset()
        hard.cat_name, hard.cat_style = keep_name, keep_style
        self.active_missions = []
        self.mission_board = generate_mission_board(4)
        self.mystery_crates = {"normal": 0, "rare": 0, "legend": 0}
        self.appraisal_session = None
        self.hard_balance_v2_applied = True
        self.hard_reset_notice = True
        self.calculate_costs_and_stats("hard")

    def set_hard_leader(self, agent_id):
        ag = self.get_agent_by_id(agent_id)
        if not ag:
            return False
        self.hard_leader_id = ag["id"]
        self.modes["hard"].cat_name = ag["name"]
        self.modes["hard"].cat_style = dict(ag["style"])
        self.save_game()
        return True

    def get_agent_restyle_cost(self, agent=None):
        ag = agent or self.get_hard_leader()
        if not ag:
            return 0
        cnt = int(ag.get("restyle_count", 0))
        if cnt <= 0:
            return 0
        base = max(1000, int(self.modes["hard"].cps * 300))
        return int(round(base * (1.8 ** (cnt - 1))))

    def get_agent_status(self, agent_id):
        # 현장 배치 요원도 작전에 파견(겸직)될 수 있으므로 파견 여부를 먼저 본다
        for m in self.active_missions:
            if agent_id in m.get("agent_ids", []):
                return "mission", m
        for slot_key, aid in self.deployed_slots.items():
            if aid == agent_id:
                return "deployed", slot_key
        return "idle", None

    def get_agent_slot(self, agent_id):
        return next((k for k, aid in self.deployed_slots.items() if aid == agent_id), None)

    def assign_agent_to_slot(self, slot_key, agent_id):
        if slot_key not in self.deployed_slots:
            return "invalid_slot"
        if agent_id is None:
            self.deployed_slots[slot_key] = None
            self.calculate_costs_and_stats("hard")
            self.save_game()
            return "unassigned"
        if not self.get_agent_by_id(agent_id):
            return "not_found"
        status, extra = self.get_agent_status(agent_id)
        if status == "mission":
            return "on_mission"
        if status == "deployed" and extra != slot_key:
            self.deployed_slots[extra] = None
        self.deployed_slots[slot_key] = agent_id
        self.calculate_costs_and_stats("hard")
        self.save_game()
        return "assigned"

    def _get_hard_slot_agent_mult(self, cat_key, mode=None):
        if (mode or self.active_mode) != "hard":
            return 1.0
        agent = self.get_agent_by_id(self.deployed_slots.get(cat_key))
        if not agent:
            return 0.0  # 요원 미배치 슬롯은 휴업
        rank_mult = AGENT_RANKS[min(
            len(AGENT_RANKS) - 1, self.modes["hard"].rebirth_tier)]["mult"]
        fur_bonus, _, _ = self.get_fur_agent_info(agent.get("fur", "cheese"))
        mult = rank_mult + fur_bonus
        if any(agent["id"] in m.get("agent_ids", []) for m in self.active_missions):
            mult *= HARD_MISSION_SLOT_MULT  # 작전 파견(겸직) 중이면 생산 감소
        return round(mult, 2)

    def graduate_current_cat(self):
        if not self.can_graduate_normal():
            return {"status": "not_ready"}
        final_style = dict(self.cat_style)
        traits = evaluate_agent_traits(final_style)
        fur_bonus, spec_name, _ = self.get_fur_agent_info(traits["fur"])
        agent_info = {
            "id": uuid.uuid4().hex[:10], "name": self.cat_name, "style": final_style,
            "fur": traits["fur"], "specialty": spec_name, "outfit_bonus": fur_bonus, "missions_done": 0,
        }
        self.graduates.append(agent_info)

        assigned_slot = next((sk for sk in ("cheese", "samsek", "black")
                             if not self.deployed_slots.get(sk)), None)
        if assigned_slot:
            self.deployed_slots[assigned_slot] = agent_info["id"]

        self.stats["graduate_count"] = self.stats.get("graduate_count", 0) + 1
        gained_sp = 0
        if not self.first_graduate_sp_claimed:
            self.first_graduate_sp_claimed = True
            self.skill_points += FIRST_GRADUATE_SP_REWARD
            gained_sp = FIRST_GRADUATE_SP_REWARD

        self.modes["normal"].reset()
        self.calculate_costs_and_stats("normal")
        self.modes["hard"].cat_name = agent_info["name"]
        self.modes["hard"].cat_style = dict(agent_info["style"])
        self.calculate_costs_and_stats("hard")
        self.save_game(force_sync=True)
        return {"status": "graduated", "assigned_slot": assigned_slot, "agent": agent_info, "traits": traits, "gained_sp": gained_sp}

    def refresh_mission_board(self, is_free=False):
        cost = 0 if is_free else max(100, int(self.modes["hard"].cps * 300))
        if cost > 0:
            if self.modes["hard"].churu < cost:
                return "insufficient_churu"
            self.modes["hard"].churu = round(
                self.modes["hard"].churu - cost, 2)
        self.mission_board = generate_mission_board(4)
        self.save_game()
        return "refreshed"

    def start_squad_mission(self, board_id, agent_ids):
        if len(self.active_missions) >= MAX_CONCURRENT_MISSIONS:
            return "max_missions"
        if not (1 <= len(agent_ids) <= 3):
            return "invalid_squad_size"
        target_board = next(
            (b for b in self.mission_board if b.get("board_id") == board_id), None)
        if not target_board:
            return "invalid_mission"
        squad = []
        for aid in agent_ids:
            ag = self.get_agent_by_id(aid)
            if not ag or self.get_agent_status(aid)[0] == "mission":
                return "agent_busy"
            squad.append(ag)

        syn = preview_squad_synergy(
            target_board, squad, self.get_mission_speed_bonus())
        now = time.time()
        mission_entry = {**target_board, "uid": uuid.uuid4().hex[:8], "agent_ids": list(
            agent_ids), "start_time": now, "end_time": now + syn["final_duration"]}
        self.active_missions.append(mission_entry)
        self.calculate_costs_and_stats("hard")  # 겸직 요원 슬롯 생산 감소 반영
        self.mission_board = [
            b for b in self.mission_board if b.get("board_id") != board_id]
        if len(self.mission_board) < 4:
            self.mission_board.extend(
                generate_mission_board(4 - len(self.mission_board)))
        self.save_game()
        return "started"

    def claim_squad_mission(self, mission_uid):
        target = next(
            (m for m in self.active_missions if m.get("uid") == mission_uid), None)
        if not target:
            return {"status": "not_found"}
        if time.time() < target["end_time"]:
            return {"status": "in_progress"}

        self.active_missions.remove(target)
        self.calculate_costs_and_stats("hard")  # 귀환한 겸직 요원 슬롯 생산 복구
        squad = [self.get_agent_by_id(aid) for aid in target.get(
            "agent_ids", []) if self.get_agent_by_id(aid)]
        res = resolve_mission_reward(
            target, squad, self.modes["hard"].cps, self.get_relic_bonuses()["mission_reward"])
        for ag in squad:
            ag["missions_done"] = ag.get("missions_done", 0) + 1

        bonus_lines = []
        keys_gained = res.get("vault_keys_gained", 0)
        hard = self.modes["hard"]  # 작전 보상 열쇠는 수령한 모드와 상관없이 항상 하드(아지트) 열쇠
        if keys_gained > 0:
            addable = min(keys_gained, MAX_VAULT_KEYS - hard.vault_keys)
            overflow = keys_gained - addable
            if addable > 0:
                hard.vault_keys += addable
                bonus_lines.append(
                    f"• 🔑 아지트 금고 열쇠 +{addable}개 확보! (보유: {hard.vault_keys}/{MAX_VAULT_KEYS}개)"
                )
            if overflow > 0:
                # 넘친 열쇠는 하드 열쇠 가격의 50%를 츄르로 환급 (상자 대체는 쌓아 두기가 너무 이득이라 폐지)
                refund = round(self.get_vault_key_price("vault", "hard") * KEY_OVERFLOW_REFUND_RATIO * overflow, 2)
                self._add_churu(refund, "hard")
                self.stats["total_churu"] = round(self.stats["total_churu"] + refund, 2)
                bonus_lines.append(
                    f"• 🔑 열쇠 한도 초과({overflow}개) → 아지트 {format_number(refund)} 츄르로 환급"
                )

        b_item = res.get("bonus_item")
        if b_item == "gacha_ticket":
            self._grant_special_ticket("gacha")
            bonus_lines.append("• 🎟️ 보너스: 행운의 룰렛권 1장!")
        elif b_item == "corp_card":
            self._grant_special_ticket("corp")
            bonus_lines.append("• 🎫 보너스: 무료 강화권 1장!")
        elif b_item == "sp":
            self.skill_points += 1
            bonus_lines.append("• 🧪 보너스: 스킬 포인트 물약 (+1 SP)!")

        c_type = res.get("crate_type")
        if c_type:
            self.mystery_crates[c_type] = self.mystery_crates.get(
                c_type, 0) + 1
            crate_names = {"normal": "📦 일반 밀수 상자",
                           "rare": "💼 희귀 밀수 상자", "legend": "👑 전설 밀수 상자"}
            bonus_lines.append(f"• 🏺 유물 전리품: {crate_names[c_type]} 1개 획득!")

        self._add_churu(res["churu_reward"], "hard")
        self.stats["hard_total_churu"] = round(self.stats.get(
            "hard_total_churu", 0.0) + res["churu_reward"], 2)
        self.stats["missions_completed"] = self.stats.get(
            "missions_completed", 0) + 1
        tags_joined = " ".join(res.get("synergy_tags", []))
        if "무지개 위장조" in tags_joined:
            self.stats["rainbow_squad_done"] = self.stats.get(
                "rainbow_squad_done", 0) + 1
        if "도플갱어 팀" in tags_joined:
            self.stats["twin_squad_done"] = self.stats.get(
                "twin_squad_done", 0) + 1

        self.stats["total_churu"] = round(
            self.stats["total_churu"] + res["churu_reward"], 2)
        self.save_game()
        return {
            "status": "claimed", "title": target["title"],
            "agent_names": ", ".join(ag["name"] for ag in squad),
            "grade": res["grade"], "reward_mult": res["reward_mult"], "synergy_tags": res["synergy_tags"],
            "churu_reward": res["churu_reward"], "bonus_msg": ("\n" + "\n".join(bonus_lines)) if bonus_lines else "",
        }

    def get_relic_bonuses(self):
        bonuses = {"prod": 0.0, "click": 0.0, "stealth": 0.0, "gacha": 0.0,
                   "offline": 0.0, "mission_reward": 0.0, "mission_speed": 0.0}
        for r_id, lv in self.relics.items():
            cfg = SECRET_RELICS.get(r_id)
            if cfg and lv > 0:
                bonuses[cfg["stat"]] = round(
                    bonuses[cfg["stat"]] + cfg["per_lv"] * lv, 4)
        return bonuses

    def start_crate_appraisal(self, tier):
        if self.appraisal_session is not None:
            return {"status": "in_progress"}
        if self.mystery_crates.get(tier, 0) <= 0 or tier not in CRATE_TIERS:
            return {"status": "no_crate"}
        self.mystery_crates[tier] -= 1
        cfg = CRATE_TIERS[tier]
        self.appraisal_session = {
            "tier": tier, "step": 0, "relic_chance": cfg["base_relic"],
            "current_churu": max(250.0, round(self.modes["hard"].cps * 60 * cfg["mins"], 2)),
        }
        self.save_game()
        return {"status": "started", "session": dict(self.appraisal_session)}

    def push_crate_appraisal(self):
        sess = self.appraisal_session
        if not sess:
            return {"status": "no_session"}
        if sess["step"] >= len(APPRAISAL_SUCCESS_RATES):
            return self.claim_crate_appraisal()
        if random.random() < APPRAISAL_SUCCESS_RATES[sess["step"]]:
            sess["step"] += 1
            sess["current_churu"] = round(sess["current_churu"] * 2.0, 2)
            sess["relic_chance"] = min(
                0.95, round(sess["relic_chance"] + 0.15, 2))
            self.save_game()
            return {"status": "success", "session": dict(sess)}
        salvage = round(sess["current_churu"] * 0.20, 2)
        self.appraisal_session = None
        self._add_churu(salvage, "hard")
        self.stats["total_churu"] = round(
            self.stats["total_churu"] + salvage, 2)
        self.save_game()
        return {"status": "failed", "salvage": salvage}

    def claim_crate_appraisal(self):
        sess = self.appraisal_session
        if not sess:
            return {"status": "no_session"}
        self.appraisal_session = None
        payout = sess["current_churu"]
        self.stats["crate_appraised"] = self.stats.get(
            "crate_appraised", 0) + 1
        self.stats["hard_total_churu"] = round(
            self.stats.get("hard_total_churu", 0.0) + payout, 2)
        self._add_churu(payout, "hard")
        self.stats["total_churu"] = round(
            self.stats["total_churu"] + payout, 2)

        relic_res = None
        if random.random() < sess["relic_chance"]:
            pool = list(set([r for r, lv in self.relics.items() if lv < 5] + [
                        r for r in SECRET_RELICS if r not in self.relics])) or list(SECRET_RELICS.keys())
            picked_id = random.choice(pool)
            prev_lv = self.relics.get(picked_id, 0)
            if prev_lv == 0:
                self.relics[picked_id] = 1
                self.skill_points += 1
                relic_res = {
                    "id": picked_id, "name": SECRET_RELICS[picked_id]["name"], "is_new": True, "lv": 1}
            elif prev_lv < 5:
                # 레벨이 높을수록 강화 성공률이 낮아짐. 실패하면 위로금(정산액의 일부)만 지급
                if random.random() < self.get_relic_upgrade_rate(prev_lv):
                    self.relics[picked_id] = prev_lv + 1
                    relic_res = {
                        "id": picked_id, "name": SECRET_RELICS[picked_id]["name"], "is_new": False, "lv": prev_lv + 1}
                else:
                    consolation = round(payout * RELIC_FAIL_CONSOLATION, 2)
                    self._add_churu(consolation, "hard")
                    self.stats["total_churu"] = round(self.stats["total_churu"] + consolation, 2)
                    relic_res = {
                        "id": picked_id, "name": SECRET_RELICS[picked_id]["name"], "is_new": False,
                        "lv": prev_lv, "failed": True, "consolation": consolation}

        self.calculate_costs_and_stats("normal")
        self.calculate_costs_and_stats("hard")
        self.save_game()
        return {"status": "claimed", "payout": payout, "relic": relic_res}

    def buy_vault_key(self, key_type="vault"):
        is_core = (key_type == "core")
        cur_cnt = self.core_keys if is_core else self.vault_keys
        if cur_cnt >= MAX_VAULT_KEYS:
            return "max_keys"

        price = self.get_vault_key_price(key_type)
        if self.churu < price:
            return "insufficient"

        self.churu = round(self.churu - price, 2)
        if is_core:
            self.core_keys += 1
        else:
            self.vault_keys += 1

        self.save_game()
        return "success"

    def start_vault_session(self, tier, support_ids):
        if self.vault_session is not None or tier not in VAULT_TIERS:
            return {"status": "invalid"}
        cfg = VAULT_TIERS[tier]
        if cfg.get("hard_only") and len(self.graduates) == 0:
            return {"status": "hard_only"}

        is_core = (cfg.get("key_type") == "core")
        cur_keys = self.core_keys if is_core else self.vault_keys
        if cur_keys < cfg["key_cost"]:
            return {"status": "no_keys"}
        if len(support_ids) > 2:
            return {"status": "too_many_agents"}

        allow_skill = cfg.get("allow_skill", False)
        valid_ids = list(dict.fromkeys(
            aid for aid in support_ids if self.get_agent_by_id(aid) is not None
        )) if (allow_skill and len(self.graduates) > 0) else []  # 같은 요원 중복 선택 방지

        if is_core:
            self.core_keys -= cfg["key_cost"]
        else:
            self.vault_keys -= cfg["key_cost"]

        secret = random.sample(range(10), k=cfg["digits"])
        self.vault_session = {
            "mode": self.active_mode,
            "tier": tier, "secret": secret, "digits": cfg["digits"], "max_turns": cfg["max_turns"],
            "turn": 0, "ep": 2 if allow_skill else 0, "support_ids": valid_ids,
            "all_clues": generate_vault_clues(secret), "unlocked_clues": 1,
            "history": [], "skill_logs": [], "revealed_pos": [],
            "eliminated_nums": [], "memo_marks": {},
        }
        self.save_game()
        return {"status": "started"}

    def submit_vault_guess(self, guess_digits):
        sess = self.vault_session
        if not sess:
            return {"status": "no_session"}
        n = sess["digits"]
        if len(guess_digits) != n or len(set(guess_digits)) != n:
            return {"status": "invalid_digits"}

        sess["turn"] += 1
        charkak, dalgrak = evaluate_vault_guess(sess["secret"], guess_digits)
        sess["history"].append({
            "turn": sess["turn"], "digits": list(guess_digits),
            "sync": charkak, "exist": dalgrak,
        })

        if charkak == n:
            cfg = VAULT_TIERS[sess["tier"]]
            target_mode = sess.get("mode", self.active_mode)
            is_genius = (sess["turn"] <= 2)

            base_churu = float(self.get_vault_clear_reward(
                sess["tier"], target_mode))
            churu_reward = round(base_churu * (2.0 if is_genius else 1.0), 2)
            crate_reward = roll_vault_crate(sess["tier"], is_genius) if target_mode == "hard" else None

            self._add_churu(churu_reward, target_mode)
            self.stats["total_churu"] = round(
                self.stats["total_churu"] + churu_reward, 2)
            if crate_reward:
                self.mystery_crates[crate_reward] = self.mystery_crates.get(
                    crate_reward, 0) + 1

            if target_mode == "hard":
                self.stats["hard_total_churu"] = round(
                    self.stats.get("hard_total_churu", 0.0) + churu_reward, 2)
            if sess["tier"] not in ("sim", "core_sim"):
                self.stats["vault_cracked"] = self.stats.get(
                    "vault_cracked", 0) + 1
                if is_genius:
                    self.stats["vault_genius"] = self.stats.get(
                        "vault_genius", 0) + 1
                if sess["tier"] == "core" and not sess.get("skill_logs"):
                    self.stats["core_no_skill_cracked"] = self.stats.get(
                        "core_no_skill_cracked", 0) + 1

            self.vault_session = None
            self.save_game(force_sync=True)
            return {
                "status": "cracked", "turn": sess["turn"], "is_genius": is_genius,
                "churu": churu_reward, "crate": crate_reward, "mode": target_mode,
            }

        if sess["turn"] >= sess["max_turns"]:
            ans = "".join(map(str, sess["secret"]))
            self.stats["vault_failed"] = self.stats.get("vault_failed", 0) + 1
            self.vault_session = None
            self.save_game()
            return {"status": "failed", "answer": ans}

        if sess["unlocked_clues"] < len(sess["all_clues"]):
            sess["unlocked_clues"] += 1
        self.save_game()
        return {"status": "continue", "sync": charkak, "exist": dalgrak}

    def use_vault_skill(self, agent_id):
        sess = self.vault_session
        if not sess or agent_id not in sess.get("support_ids", []):
            return {"status": "invalid"}
        ag = self.get_agent_by_id(agent_id)
        if not ag:
            return {"status": "not_found"}
        res = execute_agent_hack_skill(sess, ag)
        if res.get("status") == "ok":
            self.save_game()
        return res

    def _get_vault_ref_churu(self, mode=None):
        m = mode or self.active_mode
        st = self.modes[m]
        tier = st.rebirth_tier
        if tier <= 0:
            ref = REBIRTH_MILESTONES[0]["req_churu"]
        else:
            idx = min(tier - 1, len(REBIRTH_MILESTONES) - 1)
            ref = REBIRTH_MILESTONES[idx]["req_churu"]
        # 하드는 수입이 HARD_INCOME_MULT배라서 열쇠 가격·금고 보상 기준도 같은 배율로 맞춤
        return ref * HARD_INCOME_MULT if m == "hard" else ref

    def get_vault_key_price(self, key_type="vault", mode=None):
        ref = self._get_vault_ref_churu(mode)
        ratio = 0.15 if key_type == "core" else 0.10
        return max(100, int(round(ref * ratio)))

    def get_vault_clear_reward(self, tier_key, mode=None):
        cfg = VAULT_TIERS[tier_key]
        if tier_key == "sim":
            return max(50, int(round(self._get_vault_ref_churu(mode) * 0.10 * (1.0 + self.get_skill_effect("sy_vault_bonus")))))
        entry_cost = self.get_vault_key_price(
            cfg["key_type"], mode) * cfg["key_cost"]
        bonus = 1.0 + self.get_skill_effect("sy_vault_bonus")
        return int(round(entry_cost * 2.25 * bonus))

    # ==========================================
    # 7. 서브 시스템 위임 & 세이브/로드
    # ==========================================

    def get_bail_cost(self): return self.gacha.get_bail_cost()
    def pay_bail(self): return self.gacha.pay_bail()
    def start_gacha(
        self, bet_amount): return self.gacha.start_gacha(bet_amount)

    def start_bonus_gacha(self): return self.gacha.start_bonus_gacha()

    def resolve_gacha(self, bet_amount, bet_ratio): return self.gacha.resolve_gacha(
        bet_amount, bet_ratio)

    def get_leave_ticket_cost(
        self): return self.attendance.get_leave_ticket_cost()

    def _roll_daily_attendance_bonuses(
        self, streak): return self.attendance.roll_daily_attendance_bonuses(streak)

    def recover_streak_with_leave(self, prev_streak, is_today_weekday): return self.attendance.recover_streak_with_leave(
        prev_streak, is_today_weekday)

    def claim_main_entry_rewards(
        self): return self.attendance.claim_main_entry_rewards()

    def save_game(self, force_sync=False): self.saver.save_game(
        force_sync=force_sync)

    def load_game(self): self.saver.load_game()

    def reset_game(self):
        self.init_data()
        self.saver.delete_save_files()
