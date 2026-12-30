# secret_codes.py
import time
from config import REBIRTH_MILESTONES
from core.game_data import format_number

# 구조:
# "입력할_코드": {
#     "message": "엔터 입력 시 해당 줄에 표시될 텍스트",
#     "keep": True(남김) / False(1.2초 후 자동 삭제),
#     "reward_type": None | "add_churu" | "mult_churu" | "cps_minutes" |
#                    "add_sp" | "add_keys" | "rebirth_up" | "toggle_infinite",
#     "value": 보상 수치,
# }

SECRET_CODE_BOOK = {
    "developer_info": {
        "message": "@ji__oooo",
        "keep": True,
        "reward_type": None,
        "value": 0,
    },
    "year_end_bonus": {
        "message": "submitted.",
        "keep": False,
        "reward_type": "add_churu",
        "value": 1_000_000_000_000_000,
    },
    "show me the churu": {
        "message": "submitted.",
        "keep": False,
        "reward_type": "mult_churu",
        "value": 2.0,  # 현재 보유 츄르 2배
    },
    "bonus_payday": {
        "message": "submitted.",
        "keep": False,
        "reward_type": "cps_minutes",
        "value": 60,   # 현재 초당 생산량(CPS) 60분치 지급
    },
    "promotion_approved": {
        "message": "approved.",
        "keep": False,
        "reward_type": "rebirth_up",
        "value": 1,    # 현재 모드 환생 단계 +1 (츄르·고양이 초기화 없음)
    },
    "corporate_card_unlimited": {
        "message": "toggled.",
        "keep": False,
        "reward_type": "toggle_infinite",
        "value": 1,
    },
    "express_delivery": {
        "message": "delivered.",
        "keep": False,
        "reward_type": "finish_missions",
        "value": 1,    # 진행 중인 비밀 작전(택배)을 전부 즉시 도착 처리 (보상은 수령 시 지급)
    },
}


def execute_secret_code(code_str, data):
    """코드가 유효하면 보상을 지급하고 결과 딕셔너리를 반환, 아니면 None 반환"""
    entry = SECRET_CODE_BOOK.get(code_str)
    if not entry:
        return None

    r_type = entry.get("reward_type")
    val = entry.get("value", 0)
    notice = ""

    if r_type == "add_churu" and val > 0:
        data._add_churu(val)
        notice = f"+{format_number(val)}원"
    elif r_type == "mult_churu" and val > 1:
        gain = max(1000.0, round(data.churu * (val - 1.0), 2))
        data._add_churu(gain)
        notice = f"+{format_number(gain)}원"
    elif r_type == "cps_minutes" and val > 0:
        gain = max(1000.0, round(max(10, data.cps) * 60 * val, 2))
        data._add_churu(gain)
        notice = f"+{format_number(gain)}원"
    elif r_type == "add_sp" and val > 0:
        data.skill_points += int(val)
        notice = f"+{int(val)} SP"
    elif r_type == "add_keys" and val > 0:
        data.vault_keys = min(10, data.vault_keys + int(val))
        notice = f"열쇠 +{int(val)}개"
    elif r_type == "rebirth_up" and val > 0:
        # 환생 단계만 올림 (츄르·고양이·업그레이드는 그대로). 첫 돌파 SP는 일반 환생처럼 지급
        status, _ = data.check_next_rebirth_milestone()
        if status == "cursed":
            notice = "위약금 정산 후 가능"
        elif status == "max_tier":
            notice = "최고 등급"
        else:
            up = min(int(val), data.get_max_rebirth_tier() - data.rebirth_tier)
            sp = 0
            for _ in range(up):
                data.rebirth_tier += 1
                data.stats["rebirth_count"] = data.stats.get("rebirth_count", 0) + 1
                sp += data._grant_rebirth_tier_sp_if_new(data.active_mode, data.rebirth_tier)
            data.sync_static_stats()
            data.calculate_costs_and_stats()
            notice = f"{data.rebirth_tier}등급 달성" + (f" (+{sp} SP)" if sp else "")
    elif r_type == "finish_missions":
        now = time.time()
        cnt = 0
        for m in data.active_missions:
            if m["end_time"] > now:
                m["end_time"] = now
                cnt += 1
        notice = f"택배 {cnt}건 즉시 도착" if cnt else "배송 중인 택배 없음"
    elif r_type == "toggle_infinite":
        data.infinite_churu = not getattr(data, "infinite_churu", False)
        notice = "INFINITIE CHURU ON" if data.infinite_churu else "INFINITE CHURU OFF"

    if r_type is not None:
        data.save_game()

    return {
        "message": entry.get("message", "[commit] 완료"),
        "keep": bool(entry.get("keep", False)),
        "has_reward": (r_type is not None),
        "notice": notice,
    }
