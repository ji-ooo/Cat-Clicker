# gacha_system.py
import random
from config import (
    GACHA_OUTCOMES,
    GACHA_PENALTY_MIN_RATIO,
    BONUS_GACHA_RATIO,
    BAIL_COST_RATIO,
    REBIRTH_MILESTONES,
)


class GachaSystem:
    def __init__(self, data):
        self.data = data

    def get_bail_cost(self):
        d = self.data
        if not d.is_cursed or d.rebirth_tier <= 0:
            return 0
        original_req = REBIRTH_MILESTONES[d.rebirth_tier - 1]["req_churu"]
        return int(original_req * BAIL_COST_RATIO)

    def pay_bail(self):
        d = self.data
        if not d.is_cursed:
            return "not_cursed"
        cost = self.get_bail_cost()
        if d.churu >= cost:
            d.churu -= cost
            d.is_cursed = False
            d.stats["bail_paid_count"] = d.stats.get("bail_paid_count", 0) + 1
            d.calculate_costs_and_stats()
            d.save_game()
            return "success"
        return "insufficient"

    def start_gacha(self, bet_amount):
        d = self.data
        try:
            bet_amount = round(float(bet_amount), 2)
        except (ValueError, TypeError):
            return {"status": "invalid_bet"}

        if bet_amount < 0.01 or bet_amount > round(d.churu, 2):
            return {"status": "invalid_bet"}

        bet_ratio = bet_amount / d.churu if d.churu > 0 else 0.0
        d.churu = round(max(0.0, d.churu - bet_amount), 2)
        d.save_game()
        return {"status": "started", "bet": bet_amount, "bet_ratio": bet_ratio}

    def start_bonus_gacha(self):
        d = self.data
        if d.get_total_bonus_gacha() <= 0:
            return {"status": "no_ticket"}

        if d.temp_bonus_gacha_tickets > 0:
            d.temp_bonus_gacha_tickets -= 1
        else:
            d.bonus_gacha_tickets -= 1

        virtual_bet = max(100.0, round(d.churu * BONUS_GACHA_RATIO, 2))
        d.save_game()
        return {"status": "started", "bet": virtual_bet, "bet_ratio": 0.0}

    def _record_gacha_loss(self, lost_amount):
        d = self.data
        d.stats["gacha_total_lost"] = round(
            d.stats["gacha_total_lost"] + max(0.0, lost_amount), 2
        )
        d.stats["gacha_lose_streak"] += 1
        if d.stats["gacha_lose_streak"] > d.stats["gacha_lose_streak_max"]:
            d.stats["gacha_lose_streak_max"] = d.stats["gacha_lose_streak"]

    def resolve_gacha(self, bet_amount, bet_ratio):
        d = self.data
        roll = random.random() * 100.0

        outcome_status = "lose"
        multiplier = 0.25
        for threshold, status, mult in GACHA_OUTCOMES:
            if roll < threshold:
                outcome_status = status
                multiplier = mult
                break

        if outcome_status == "penalty":
            if bet_ratio >= GACHA_PENALTY_MIN_RATIO:
                if d.rebirth_tier > 0:
                    if not d.is_cursed:
                        d.is_cursed = True
                        self._record_gacha_loss(bet_amount)
                        d.calculate_costs_and_stats()
                        d.save_game()
                        return {
                            "status": "cursed",
                            "payout": 0,
                            "bet": bet_amount,
                            "bail_cost": self.get_bail_cost(),
                        }
                    else:
                        d.rebirth_tier = max(0, d.rebirth_tier - 1)
                        d.is_cursed = False
                        d.stats["demoted_count"] = d.stats.get(
                            "demoted_count", 0) + 1
                        self._record_gacha_loss(bet_amount)
                        d.calculate_costs_and_stats()
                        d.save_game()
                        return {
                            "status": "demoted",
                            "payout": 0,
                            "bet": bet_amount,
                            "new_tier": d.rebirth_tier,
                        }
                else:
                    lost_all = d.churu
                    d.churu = 0.0
                    d.stats["bankrupt_count"] = d.stats.get(
                        "bankrupt_count", 0) + 1
                    self._record_gacha_loss(bet_amount + lost_all)
                    d.save_game()
                    return {
                        "status": "bankrupt",
                        "payout": 0,
                        "bet": bet_amount,
                        "lost_extra": lost_all,
                    }
            outcome_status = "lose"
            multiplier = 0.25

        if outcome_status in ("jackpot", "win"):
            multiplier += d.get_achievement_stat_bonuses()["gacha"]

        payout = round(bet_amount * multiplier, 2)
        d._add_churu(payout)

        if outcome_status in ("jackpot", "win"):
            d.stats["total_churu"] = round(
                d.stats["total_churu"] + max(0.0, payout - bet_amount), 2
            )
            d.stats["gacha_lose_streak"] = 0
            if outcome_status == "jackpot" and bet_ratio >= 0.99 and payout >= 1_000_000_000_000:
                d.stats["gacha_allin_jackpot"] += 1
        elif outcome_status == "draw":
            d.stats["gacha_lose_streak"] = 0
        else:
            self._record_gacha_loss(bet_amount - payout)

        return {"status": outcome_status, "payout": payout, "bet": bet_amount}
