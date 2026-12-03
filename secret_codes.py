# secret_codes.py
from core.game_data import format_number

# 구조:
# "입력할_코드": {
#     "message": "엔터 입력 시 해당 줄에 표시될 텍스트",
#     "keep": True(남김) / False(1.2초 후 자동 삭제),
#     "reward_type": None | "add_churu" | "mult_churu" | "cps_minutes" | "add_sp" | "add_keys",
#     "value": 보상 수치,
# }

SECRET_CODE_BOOK = {
    "developer_info": {
        "message": "@ji__oooo",
        "keep": True,
        "reward_type": None,
        "value": 0,
    },
    # --- 아래는 돈 복사 치트 코드 예시 (원하시는 코드로 수정/추가해서 쓰세요) ---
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

    if r_type is not None:
        data.save_game()

    return {
        "message": entry.get("message", "[commit] 완료"),
        "keep": bool(entry.get("keep", False)),
        "has_reward": (r_type is not None),
        "notice": notice,
    }
