# game_data.py
import json
import os
import sys
import random
import base64
from config import (
    STYLE_CATALOG,
    ACHIEVEMENTS,
    REBIRTH_MILESTONES,
    INITIAL_CATS,
    INITIAL_UPGRADES,
    CAT_MILESTONES,
    BAIL_COST_RATIO,
    XOR_SECRET_KEY,
    GACHA_OUTCOMES,
    GACHA_PENALTY_MIN_RATIO,
    MAX_CHURU,
)


def format_number(n):
    try:
        n = round(float(n), 2)
    except (ValueError, TypeError):
        return str(n)

    if n < 1000:
        return f"{int(n)}" if n.is_integer() else f"{n:.2f}"

    units = ['', 'K', 'M', 'B', 'T']
    unit_index = 0

    while n >= 1000 and unit_index < len(units) - 1:
        n /= 1000.0
        unit_index += 1

    return f"{int(n)}{units[unit_index]}" if n.is_integer() else f"{n:.2f}{units[unit_index]}"


class GameData:
    def __init__(self):
        if getattr(sys, 'frozen', False):
            self.base_path = os.path.dirname(sys.executable)
        else:
            self.base_path = os.path.dirname(os.path.abspath(__file__))

        self.save_file_path = os.path.join(self.base_path, "save_data.json")

        self.init_data()
        self.load_game()

    def init_data(self):
        """데이터 초기 설정값 및 밸런스 상수 부여"""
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
            # 신규 업적 추적용 통계
            "cat_cheese_count": 0,
            "cat_samsek_count": 0,
            "cat_black_count": 0,
            "cat_total_count": 0,
            "click_upg_level": 0,
            "overtime_level": 0,
            "feeder_level": 0,
            "bail_paid_count": 0,
            "bankrupt_count": 0,
            "renamed_count": 0,
            "stealth_buy_count": 0,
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

        # [환생 시스템] 영구 유지 데이터
        self.rebirth_tier = 0
        self.total_rebirth_bonus = 0.0
        self.is_cursed = False

        self.rebirth_milestones = REBIRTH_MILESTONES
        self.cat_milestones = CAT_MILESTONES

        # 고양이 기본 데이터 복제 초기화
        self.cats = {
            key: {
                **cfg,
                "count": 0,
                "cost": cfg["base_cost"],
                "cost_ten": cfg["base_cost"],
            }
            for key, cfg in INITIAL_CATS.items()
        }

        # 업그레이드 기본 데이터 복제 초기화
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
    #  단일화된 효율 및 만렙 계산 API
    # ─────────────────────────────────────────
    def is_upgrade_maxed(self, key):
        upg = self.upgrades.get(key)
        if not upg:
            return False
        max_lvl = upg.get("max_level")
        return max_lvl is not None and upg["level"] >= max_lvl

    def get_achievement_stat_bonuses(self):
        bonuses = {"prod": 0.0, "click": 0.0,
                   "stealth": 0.0, "tray": 0.0, "gacha": 0.0}
        for ach in ACHIEVEMENTS:
            if ach["id"] in self.unlocked_achievements:
                rew = ach["reward"]
                if len(rew) >= 3 and rew[0] == "stat_bonus":
                    bonuses[rew[1]] = round(
                        bonuses.get(rew[1], 0.0) + rew[2], 4)
        return bonuses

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
        """캣닙 보너스 퍼센트(정수) 반환"""
        lvl = self.upgrades["catnip"]["level"]
        return (lvl * 5) + ((lvl // 5) * 20)

    # ─────────────────────────────────────────
    #  업적 및 꾸미기 스타일
    # ─────────────────────────────────────────
    def evaluate_achievements(self):
        paid_cnt = sum(
            1 for cat, items in self.unlocked_styles.items()
            for item in items if self.get_style_info(cat, item)[0] > 0
        )
        self.stats["boutique_bought"] = paid_cnt

        # 실시간 보유량/레벨 스탯 동기화
        self.stats["cat_cheese_count"] = self.cats["cheese"]["count"]
        self.stats["cat_samsek_count"] = self.cats["samsek"]["count"]
        self.stats["cat_black_count"] = self.cats["black"]["count"]
        self.stats["cat_total_count"] = sum(
            c["count"] for c in self.cats.values())
        self.stats["click_upg_level"] = self.upgrades["glove"]["level"] + \
            self.upgrades["massage"]["level"]
        self.stats["overtime_level"] = self.upgrades["overtime"]["level"]
        self.stats["feeder_level"] = self.upgrades["feeder"]["level"]
        if self.cat_name != "밤티냥이":
            self.stats["renamed_count"] = max(
                1, self.stats.get("renamed_count", 0))

        newly = []
        for ach in ACHIEVEMENTS:
            if ach["id"] not in self.unlocked_achievements and self.stats.get(ach["stat"], 0) >= ach["goal"]:
                self.unlocked_achievements.add(ach["id"])
                newly.append(ach)

        if newly:
            for ach in newly:
                rew = ach["reward"]
                if len(rew) == 2:
                    slot, item_key = rew
                    self.unlocked_styles.setdefault(slot, [])
                    if item_key not in self.unlocked_styles[slot]:
                        self.unlocked_styles[slot].append(item_key)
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
        """(가격, 보너스) 튜플 반환"""
        entry = STYLE_CATALOG.get(category, {}).get(item_key)
        if not entry:
            return (0, 0.0)
        return (entry[1], entry[2])

    def buy_or_equip_style(self, category, item_key):
        if category == "blush":
            self.cat_style["blush"] = bool(item_key)
            self.save_game()
            return "equipped"

        unlocked = self.unlocked_styles.setdefault(category, [])
        if item_key in unlocked:
            self.cat_style[category] = item_key
            self.save_game()
            return "equipped"

        price, _ = self.get_style_info(category, item_key)
        if price < 0:
            return "locked_hidden"

        if self.churu >= price:
            self.churu -= price
            unlocked.append(item_key)
            self.cat_style[category] = item_key
            self.calculate_costs_and_stats()
            self.save_game()
            return "purchased"

        return "insufficient"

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
        self.calculate_costs_and_stats()
        self.save_game()
        return "purchased" if unowned_items else "equipped"

    # ─────────────────────────────────────────
    #  환생 및 저주(보석금)
    # ─────────────────────────────────────────
    def get_effective_rebirth_tier(self):
        if self.is_cursed and self.rebirth_tier > 0:
            return max(0, self.rebirth_tier - 1)
        return self.rebirth_tier

    def get_bail_cost(self):
        if not self.is_cursed or self.rebirth_tier <= 0:
            return 0
        original_req = self.rebirth_milestones[self.rebirth_tier - 1]["req_churu"]
        return int(original_req * BAIL_COST_RATIO)

    def pay_bail(self):
        if not self.is_cursed:
            return "not_cursed"
        cost = self.get_bail_cost()
        if self.churu >= cost:
            self.churu -= cost
            self.is_cursed = False
            self.stats["bail_paid_count"] = self.stats.get(
                "bail_paid_count", 0) + 1
            self.calculate_costs_and_stats()
            self.save_game()
            return "success"
        return "insufficient"

    # ─────────────────────────────────────────
    #  가챠 로직
    # ─────────────────────────────────────────

    def start_gacha(self, bet_amount):
        try:
            bet_amount = round(float(bet_amount), 2)
        except (ValueError, TypeError):
            return {"status": "invalid_bet"}

        if bet_amount < 0.01 or bet_amount > round(self.churu, 2):
            return {"status": "invalid_bet"}

        bet_ratio = bet_amount / self.churu if self.churu > 0 else 0.0
        self.churu = round(max(0.0, self.churu - bet_amount), 2)
        self.save_game()
        return {"status": "started", "bet": bet_amount, "bet_ratio": bet_ratio}

    def _record_gacha_loss(self, lost_amount):
        self.stats["gacha_total_lost"] = round(
            self.stats["gacha_total_lost"] + max(0.0, lost_amount), 2
        )
        self.stats["gacha_lose_streak"] += 1
        if self.stats["gacha_lose_streak"] > self.stats["gacha_lose_streak_max"]:
            self.stats["gacha_lose_streak_max"] = self.stats["gacha_lose_streak"]

    def resolve_gacha(self, bet_amount, bet_ratio):
        roll = random.random() * 100.0

        outcome_status = "lose"
        multiplier = 0.25
        for threshold, status, mult in GACHA_OUTCOMES:
            if roll < threshold:
                outcome_status = status
                multiplier = mult
                break

        # 1. 극악 페널티 구간 (0.6%)
        if outcome_status == "penalty":
            if bet_ratio >= GACHA_PENALTY_MIN_RATIO:
                if self.rebirth_tier > 0 and not self.is_cursed:
                    self.is_cursed = True
                    self._record_gacha_loss(bet_amount)
                    self.calculate_costs_and_stats()
                    self.save_game()
                    return {
                        "status": "cursed",
                        "payout": 0,
                        "bet": bet_amount,
                        "bail_cost": self.get_bail_cost()
                    }
                else:
                    lost_all = self.churu
                    self.churu = 0.0
                    self.stats["bankrupt_count"] = self.stats.get(
                        "bankrupt_count", 0) + 1
                    self._record_gacha_loss(bet_amount + lost_all)
                    self.save_game()
                    return {
                        "status": "bankrupt",
                        "payout": 0,
                        "bet": bet_amount,
                        "lost_extra": lost_all
                    }
            # 50% 미만 안전 베팅 시 일반 실패(0.25배)로 완화
            outcome_status = "lose"
            multiplier = 0.25

        # 2. 일반 배당 처리 (jackpot, win, draw, lose)
        if outcome_status in ("jackpot", "win"):
            multiplier += self.get_achievement_stat_bonuses()["gacha"]

        payout = round(bet_amount * multiplier, 2)
        self._add_churu(payout)

        if outcome_status in ("jackpot", "win"):
            self.stats["total_churu"] = round(
                self.stats["total_churu"] + max(0.0, payout - bet_amount), 2
            )
            self.stats["gacha_lose_streak"] = 0
            if outcome_status == "jackpot" and bet_ratio >= 0.99 and payout >= 1_000_000_000_000:
                self.stats["gacha_allin_jackpot"] += 1
        elif outcome_status == "draw":
            self.stats["gacha_lose_streak"] = 0
        else:
            self._record_gacha_loss(bet_amount - payout)

        return {"status": outcome_status, "payout": payout, "bet": bet_amount}

    # ─────────────────────────────────────────
    #  생산량 및 비용 계산
    # ─────────────────────────────────────────

    def get_cat_milestone_info(self, count):
        multiplier = 1
        next_target = None

        for req_count, mult in self.cat_milestones:
            if count >= req_count:
                multiplier = mult
            else:
                next_target = req_count
                break

        return multiplier, next_target

    def calculate_costs_and_stats(self):
        # 1. 고양이 가격 재계산
        for cat in self.cats.values():
            cat["cost"] = int(cat["base_cost"] *
                              (cat["cost_multiplier"] ** cat["count"]))
            cat["cost_ten"] = sum(
                int(cat["base_cost"] *
                    (cat["cost_multiplier"] ** (cat["count"] + i)))
                for i in range(10)
            )

        # 2. 업그레이드 가격 재계산
        for key, upg in self.upgrades.items():
            if key == "catnip":
                tier_jump = 3.5 ** (upg["level"] // 5)
                upg["cost"] = int(
                    upg["base_cost"] * (upg["cost_multiplier"] ** upg["level"]) * tier_jump)
            else:
                upg["cost"] = int(upg["base_cost"] *
                                  (upg["cost_multiplier"] ** upg["level"]))

        # 3. 환생 및 스타일/업적 보너스 배율
        effective_tier = self.get_effective_rebirth_tier()
        if effective_tier > 0:
            self.total_rebirth_bonus = self.rebirth_milestones[effective_tier - 1]["bonus"]
        else:
            self.total_rebirth_bonus = 0.0

        rebirth_multiplier = 1.0 + self.total_rebirth_bonus
        _, style_bonus = self.get_style_collection_bonus()
        ach_bonuses = self.get_achievement_stat_bonuses()

        prod_multiplier = 1.0 + style_bonus + ach_bonuses["prod"]
        click_multiplier = 1.0 + style_bonus + \
            ach_bonuses["prod"] + ach_bonuses["click"]

        # 4. 클릭 파워
        base_click_power = 1 + sum(u["level"] * u.get("power_add", 0)
                                   for u in self.upgrades.values())
        self.click_power = int(
            base_click_power * rebirth_multiplier * click_multiplier)

        # 5. 최종 CPS
        base_cps = 0
        for c in self.cats.values():
            mult, _ = self.get_cat_milestone_info(c["count"])
            base_cps += c["count"] * c["cps"] * mult

        catnip_multiplier = 1.0 + (self.get_catnip_bonus_pct() / 100.0)
        self.cps = int(base_cps * catnip_multiplier *
                       rebirth_multiplier * prod_multiplier)

    def check_next_rebirth_milestone(self):
        if self.is_cursed:
            return "cursed", None

        if self.rebirth_tier >= len(self.rebirth_milestones):
            return "max_tier", None

        next_milestone = self.rebirth_milestones[self.rebirth_tier]
        can_rebirth = self.churu >= next_milestone["req_churu"]
        return can_rebirth, next_milestone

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

        self.calculate_costs_and_stats()
        self.save_game()
        return "success"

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
            self.calculate_costs_and_stats()
            return "success"
        return "insufficient"

    def buy_cat_ten(self, key):
        cat = self.cats[key]
        if self.churu >= cat["cost_ten"]:
            self.churu -= cat["cost_ten"]
            cat["count"] += 10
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
            self.calculate_costs_and_stats()
            return "success"
        return "insufficient"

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
    #  저장 / 불러오기 (원자적 저장 적용)
    # ─────────────────────────────────────────
    def _xor_cipher(self, data_str):
        return "".join(chr(ord(c) ^ XOR_SECRET_KEY) for c in data_str)

    def save_game(self):
        save_dict = {
            "cat_name": self.cat_name,
            "cat_style": self.cat_style,
            "unlocked_styles": self.unlocked_styles,
            "unlocked_achievements": list(self.unlocked_achievements),
            "stats": self.stats,
            "churu": self.churu,
            "rebirth_tier": self.rebirth_tier,
            "is_cursed": self.is_cursed,
            "cats_count": {key: cat["count"] for key, cat in self.cats.items()},
            "upgrades_level": {key: upg["level"] for key, upg in self.upgrades.items()},
        }
        tmp_path = self.save_file_path + ".tmp"
        try:
            json_str = json.dumps(save_dict, ensure_ascii=False, indent=4)
            cipher_str = self._xor_cipher(json_str)
            encoded_str = base64.b64encode(
                cipher_str.encode('utf-8')).decode('utf-8')

            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(encoded_str)
            os.replace(tmp_path, self.save_file_path)
        except Exception as e:
            print(f"저장 실패: {e}")
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def load_game(self):
        if not os.path.exists(self.save_file_path):
            return

        save_dict = None
        try:
            with open(self.save_file_path, "r", encoding="utf-8") as f:
                raw_content = f.read().strip()

            if raw_content.startswith('{'):
                save_dict = json.loads(raw_content)
                self._apply_save_dict(save_dict)
                self.save_game()
                return
            else:
                cipher_str = base64.b64decode(
                    raw_content.encode('utf-8')).decode('utf-8')
                json_str = self._xor_cipher(cipher_str)
                save_dict = json.loads(json_str)
        except Exception as e:
            print(f"데이터 파일 오염 감지 또는 로딩 실패: {e}")
            self.init_data()
            return

        if save_dict:
            try:
                self._apply_save_dict(save_dict)
            except Exception:
                self.init_data()

    def _apply_save_dict(self, save_dict):
        self.cat_name = save_dict.get("cat_name", "밤티냥이")
        if isinstance(save_dict.get("cat_style"), dict):
            self.cat_style.update(save_dict["cat_style"])
        if isinstance(save_dict.get("unlocked_styles"), dict):
            for k, v in save_dict["unlocked_styles"].items():
                if k in self.unlocked_styles and isinstance(v, list):
                    self.unlocked_styles[k] = list(
                        set(self.unlocked_styles[k] + v))

        if isinstance(save_dict.get("unlocked_achievements"), list):
            self.unlocked_achievements = set(
                save_dict["unlocked_achievements"])
        if isinstance(save_dict.get("stats"), dict):
            for k, v in save_dict["stats"].items():
                if k in self.stats:
                    self.stats[k] = v

        self.churu = min(float(MAX_CHURU), float(save_dict.get("churu", 0.0)))
        self.rebirth_tier = save_dict.get("rebirth_tier", 0)
        self.is_cursed = bool(save_dict.get("is_cursed", False))

        if self.stats["rebirth_count"] < self.rebirth_tier:
            self.stats["rebirth_count"] = self.rebirth_tier
        if self.stats["total_churu"] < self.churu:
            self.stats["total_churu"] = self.churu

        for key, count in save_dict.get("cats_count", {}).items():
            if key in self.cats:
                self.cats[key]["count"] = count

        for key, level in save_dict.get("upgrades_level", {}).items():
            if key in self.upgrades:
                self.upgrades[key]["level"] = level

        self.evaluate_achievements()
        self.calculate_costs_and_stats()

    def reset_game(self):
        self.init_data()
        if os.path.exists(self.save_file_path):
            try:
                os.remove(self.save_file_path)
            except Exception as e:
                print(f"파일 삭제 실패: {e}")
