# core/mission_system.py
import time
import uuid
import random

MAX_CONCURRENT_MISSIONS = 2

MAX_VAULT_KEYS = 10

AGENT_RANKS = [
    {"rank_name": "수습 요원", "req_graduates": 1, "mult": 1.15},
    {"rank_name": "정예 요원", "req_graduates": 2, "mult": 1.25},
    {"rank_name": "대장 요원", "req_graduates": 3, "mult": 1.40},
    {"rank_name": "수석 요원", "req_graduates": 3, "mult": 1.60},
    {"rank_name": "그림자 간부", "req_graduates": 3, "mult": 1.85},
    {"rank_name": "비밀 국장", "req_graduates": 3, "mult": 2.15},
    {"rank_name": "전설의 지휘관", "req_graduates": 3, "mult": 2.50},
    {"rank_name": "초월 첩보원", "req_graduates": 3, "mult": 3.00},
    {"rank_name": "신화 요원", "req_graduates": 3, "mult": 3.60},
    {"rank_name": "아지트 총사령관", "req_graduates": 3, "mult": 4.30},
    {"rank_name": "우주 츄르 수호자", "req_graduates": 3, "mult": 5.00},
    # --- 11단계~ (아지트 확장 단계) ---
    {"rank_name": "은하 정보부장", "req_graduates": 3, "mult": 5.80},
    {"rank_name": "성운 첩보단장", "req_graduates": 3, "mult": 6.70},
    {"rank_name": "차원 잠입관", "req_graduates": 3, "mult": 7.70},
    {"rank_name": "시공 감시자", "req_graduates": 3, "mult": 8.80},
    {"rank_name": "별빛 그림자", "req_graduates": 3, "mult": 10.00},
    {"rank_name": "초신성 요원", "req_graduates": 3, "mult": 11.40},
    {"rank_name": "블랙홀 사령관", "req_graduates": 3, "mult": 13.00},
    {"rank_name": "다중우주 집사", "req_graduates": 3, "mult": 14.80},
    {"rank_name": "츄르 창조신", "req_graduates": 3, "mult": 16.80},
    {"rank_name": "영원의 아지트 군주", "req_graduates": 3, "mult": 19.00},
]

FUR_AGENT_SPECIALTIES = {
    "cheese": (0.10, "🤝 사교", "협상/순찰 특화 (+10%)"),
    "gray":   (0.11, "🧭 탐험", "도심 잠입 수색 (+11%)"),
    "cream":  (0.12, "🤝 사교", "친화 위장 협상 (+12%)"),
    "white":  (0.13, "🔮 신비", "특수/기밀 작전 특화 (+13%)"),
    "blue":   (0.14, "🔑 첩보", "암호/정보 수집 특화 (+14%)"),
    "choco":  (0.15, "🧭 탐험", "야간 정밀 수색 특화 (+15%)"),
    "black":  (0.16, "🔑 첩보", "그림자 은신 해독 (+16%)"),
    "gold":   (0.20, "🔮 신비", "전설의 황금 지휘 (+20%)"),
}

SET_AGENT_FUR_MAP = {
    "chiikawa": "white",   # 🔮 신비 (+13%)
    "hachiware": "blue",   # 🔑 첩보 (+14%)
    "usagi": "gold",       # 🔮 신비 (+20%)
}

PATTERN_TIME_BONUS = {
    "none":   (0.00, "없음", "기본 기동"),
    "tabby":  (0.10, "야외", "숲/골목 위장 (-10%)"),
    "patch":  (0.10, "야외", "도심 은폐 (-10%)"),
    "calico": (0.15, "도심", "친화 위장 (-15%)"),
    "tuxedo": (0.15, "도심", "잠입 정장 (-15%)"),
    "point":  (0.15, "전체", "고속 민첩 (-15%)"),
    "galaxy": (0.25, "전체", "차원 도약 (-25%)"),
}

HAT_TIME_BONUS = {
    "none":       (0.00, "미착용"),
    "sprout":     (0.05, "자연 위장 (-5%)"),
    "ribbon":     (0.05, "신속 연락 (-5%)"),
    "flower":     (0.05, "평화 위장 (-5%)"),
    "beanie":     (0.06, "야간 방한 (-6%)"),
    "frog":       (0.06, "우천 기동 (-6%)"),
    "party":      (0.06, "교란 작전 (-6%)"),
    "headphones": (0.10, "무선 지휘 (-10%)"),
    "crown":      (0.10, "황실 특권 (-10%)"),
    "halo":       (0.15, "축복 가속 (-15%)"),
    "ninja":      (0.15, "초고속 은신 (-15%)"),
    "nightcap":   (0.15, "꿈속 첩보 (-15%)"),
}

MISSION_TEMPLATES = [
    ("🌙 야간 골목 순찰", 3600, 50, "야외", "gacha_ticket"),
    ("🏙️ 번화가 첩보 수집", 3600, 50, "도심", "gacha_ticket"),
    ("💎 비밀 금고 잠입", 10800, 160, "야외", "corp_card"),
    ("🎩 거물 집사 비밀 협상", 10800, 160, "도심", "gacha_ticket"),
    ("📡 암호 통신망 감청", 14400, 220, "전체", "corp_card"),
    ("🔥 그림자 본부 극비 작전", 21600, 360, "전체", "sp"),
]

SECRET_RELICS = {
    "golden_bell": {"name": "🔔 황금 고양이 방울", "stat": "prod", "per_lv": 0.08, "desc": "노말·하드 전체 생산력 +8%/Lv"},
    "shadow_cloak": {"name": "🧥 그림자 첩보 망토", "stat": "stealth", "per_lv": 0.04, "desc": "스텔스 & 트레이 효율 +4%/Lv"},
    "velvet_glove": {"name": "🧤 왕실 벨벳 장갑", "stat": "click", "per_lv": 0.12, "desc": "전체 클릭 파워 +12%/Lv"},
    "lucky_coin": {"name": "🪙 양면의 행운 주화", "stat": "gacha", "per_lv": 0.05, "desc": "가챠 대박·성공 배당률 +5%p/Lv"},
    "compass_relic": {"name": "🧭 고대 나침반", "stat": "mission_reward", "per_lv": 0.10, "desc": "비밀 작전 츄르 보상 +10%/Lv"},
    "chronos_sand": {"name": "⏳ 시간의 모래시계", "stat": "mission_speed", "per_lv": 0.03, "desc": "비밀 작전 소요 시간 -3%/Lv"},
    "catnip_crown": {"name": "👑 고대 캣닙 왕관", "stat": "prod", "per_lv": 0.12, "desc": "노말·하드 전체 생산력 +12%/Lv"},
    "infinite_churu": {"name": "🧪 무한의 츄르 앰플", "stat": "offline", "per_lv": 0.06, "desc": "오프라인 방치 효율 +6%/Lv"},
}

CRATE_TIERS = {
    "normal": {"name": "📦 일반 밀수 상자", "mins": 15, "base_relic": 0.18, "color": "#CBD5E0"},
    "rare":   {"name": "💼 희귀 밀수 상자", "mins": 40, "base_relic": 0.35, "color": "#63B3ED"},
    "legend": {"name": "👑 전설 밀수 상자", "mins": 90, "base_relic": 0.65, "color": "#FFD700"},
}

APPRAISAL_SUCCESS_RATES = [0.75, 0.60, 0.45, 0.30]

# 이미 가진 유물이 뽑혔을 때 현재 레벨별 강화 성공률 (Lv.1→2는 100%, Lv.4→5는 40%)
RELIC_UPGRADE_RATES = {1: 1.00, 2: 0.80, 3: 0.60, 4: 0.40}
# 강화 실패 시 위로금: 이번 감정 정산액의 비율
RELIC_FAIL_CONSOLATION = 0.30


def evaluate_agent_traits(style_dict):
    active_set = style_dict.get("set", "none")
    fur = SET_AGENT_FUR_MAP.get(active_set, style_dict.get("fur", "cheese"))
    pattern = style_dict.get("pattern", "none")
    hat = style_dict.get("hat", "none")

    _, spec_name, _ = FUR_AGENT_SPECIALTIES.get(
        fur, FUR_AGENT_SPECIALTIES["cheese"])
    pat_cut, pat_env, pat_desc = PATTERN_TIME_BONUS.get(
        pattern, PATTERN_TIME_BONUS["none"])
    hat_cut, hat_desc = HAT_TIME_BONUS.get(hat, (0.05, "전술 장비 (-5%)"))

    return {
        "fur": fur,
        "specialty": spec_name,
        "pattern": pattern,
        "pat_env": pat_env,
        "pat_cut": pat_cut,
        "pat_desc": pat_desc,
        "hat": hat,
        "hat_cut": hat_cut,
        "hat_desc": hat_desc,
    }


def generate_mission_board(count=4):
    spec_choices = ["🔑 첩보", "🤝 사교", "🧭 탐험", "🔮 신비"]
    synergy_choices = [
        ("rainbow", "🌈 서로 다른 털색 3인"),
        ("twins", "👯 같은 털색 2인 이상"),
        ("any", "🐾 자유 소대 편성"),
    ]
    board = []
    picked = random.sample(MISSION_TEMPLATES, k=min(
        count, len(MISSION_TEMPLATES)))
    for title, dur_sec, cps_mins, env_tag, bonus_type in picked:
        req_spec = random.choice(spec_choices)
        req_syn_key, req_syn_label = random.choice(synergy_choices)
        board.append({
            "board_id": uuid.uuid4().hex[:8],
            "title": title,
            "duration_sec": dur_sec,
            "cps_minutes": cps_mins,
            "env_tag": env_tag,
            "req_specialty": req_spec,
            "req_synergy": req_syn_key,
            "req_synergy_label": req_syn_label,
            "bonus_type": bonus_type,
        })
    return board


def preview_squad_synergy(mission_cfg, agents, speed_bonus=0.0):
    if not agents:
        return {
            "reward_mult": 1.0,
            "time_cut": 0.0,
            "final_duration": mission_cfg["duration_sec"],
            "synergy_tags": [],
            "grade": "미편성",
        }

    count_bonus = {1: 0.0, 2: 0.20, 3: 0.45}.get(len(agents), 0.0)
    reward_mult = 1.0 + count_bonus
    synergy_tags = []
    if count_bonus > 0:
        synergy_tags.append(
            f"👥 {len(agents)}인 소대 편성 (+{int(count_bonus * 100)}%)")

    furs = []
    spec_matches = 0
    for ag in agents:
        tr = evaluate_agent_traits(ag.get("style", {}))
        furs.append(tr["fur"])
        if tr["specialty"] == mission_cfg["req_specialty"]:
            spec_matches += 1

    if spec_matches > 0:
        spec_bonus = spec_matches * 0.25
        reward_mult += spec_bonus
        synergy_tags.append(
            f"{mission_cfg['req_specialty']} 일치 x{spec_matches} (+{int(spec_bonus * 100)}%)"
        )

    unique_furs = set(furs)
    req_syn = mission_cfg.get("req_synergy", "any")
    if len(agents) == 3 and len(unique_furs) == 3:
        bonus = 0.55 if req_syn == "rainbow" else 0.40
        reward_mult += bonus
        synergy_tags.append(f"🌈 무지개 위장조 (+{int(bonus * 100)}%)")
    elif len(agents) >= 2 and len(unique_furs) == 1:
        bonus = 0.45 if req_syn == "twins" else 0.30
        reward_mult += bonus
        synergy_tags.append(f"👯 도플갱어 팀 (+{int(bonus * 100)}%)")

    if "gold" in unique_furs:
        reward_mult += 0.35
        synergy_tags.append("✨ 황금 특공대 (+35%)")

    total_time_cut = 0.0
    env_tag = mission_cfg.get("env_tag", "전체")
    for ag in agents:
        tr = evaluate_agent_traits(ag.get("style", {}))
        pat_cut = tr["pat_cut"]
        if pat_cut > 0:
            if env_tag == "전체" or tr["pat_env"] in ("전체", env_tag):
                total_time_cut += pat_cut
            else:
                total_time_cut += pat_cut * 0.5
        total_time_cut += tr["hat_cut"]

    avg_time_cut = round(
        min(0.65, (total_time_cut / len(agents)) + speed_bonus), 2)
    final_duration = max(
        300, int(mission_cfg["duration_sec"] * (1.0 - avg_time_cut)))

    if avg_time_cut > 0:
        synergy_tags.append(f"⚡ 기동/장비/유물 가속 (-{int(avg_time_cut * 100)}% 시간)")

    if reward_mult >= 2.1 and avg_time_cut >= 0.15:
        grade = "SSS 완벽 작전"
    elif reward_mult >= 1.65 or avg_time_cut >= 0.12:
        grade = "S 우수 편성"
    else:
        grade = "A 기본 편성"

    return {
        "reward_mult": round(reward_mult, 2),
        "time_cut": avg_time_cut,
        "final_duration": final_duration,
        "synergy_tags": synergy_tags,
        "grade": grade,
    }


def resolve_mission_reward(mission_record, agents, hard_cps, relic_mission_bonus=0.0):
    preview = preview_squad_synergy(mission_record, agents)
    base_churu = max(10, hard_cps) * 60 * mission_record["cps_minutes"]
    churu_reward = round(
        base_churu * preview["reward_mult"] * (1.0 + relic_mission_bonus), 2
    )

    grade = preview["grade"]
    crate_roll = random.random()

    # 1. 간식함/금고 열쇠: S등급 이상 +2개 확정, A등급 +1개 확정
    vault_keys_gained = 2 if grade.startswith("S") else 1

    # 2. 밀수 상자 (유물 감정용 보너스 전리품)
    crate_type = None
    if grade.startswith("SSS"):
        if random.random() < 0.75:
            crate_type = "legend" if crate_roll < 0.35 else (
                "rare" if crate_roll < 0.85 else "normal")
    elif grade.startswith("S"):
        if random.random() < 0.55:
            crate_type = "rare" if crate_roll < 0.50 else "normal"
    else:
        if random.random() < 0.35:
            crate_type = "rare" if crate_roll < 0.20 else "normal"

    # 3. 스킬 포인트 물약 & 티켓 보너스
    bonus_item = None
    if grade.startswith("SSS"):
        if random.random() < 0.65:
            bonus_item = "sp" if random.random() < 0.50 else mission_record.get(
                "bonus_type", "gacha_ticket")
    elif grade.startswith("S"):
        if random.random() < 0.45:
            bonus_item = mission_record.get("bonus_type", "gacha_ticket")
    else:
        if random.random() < 0.25:
            bonus_item = mission_record.get("bonus_type", "gacha_ticket")

    return {
        "churu_reward": churu_reward,
        "vault_keys_gained": vault_keys_gained,
        "bonus_item": bonus_item,
        "crate_type": crate_type,
        "grade": grade,
        "reward_mult": preview["reward_mult"],
        "synergy_tags": preview["synergy_tags"],
    }
