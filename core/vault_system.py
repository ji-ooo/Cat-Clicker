# core/vault_system.py
import random
from core.mission_system import evaluate_agent_traits

VAULT_TIERS = {
    "sim": {
        "normal_name": "🧸 연습용 장난감 자물쇠",
        "hard_name": "🧪 모의 자물쇠 시뮬레이터",
        "key_type": "vault",
        "key_cost": 0,
        "hard_only": False,
        "allow_skill": False,
        "digits": 4,
        "max_turns": 5,
        "cps_mins": 10,
        "color": "#90CDF4",
    },
    "standard": {
        "normal_name": "🎁 고급 츄르 간식함",
        "hard_name": "🔐 특수 보안 간식함",
        "key_type": "vault",
        "key_cost": 1,
        "hard_only": False,
        "allow_skill": False,
        "digits": 4,
        "max_turns": 5,
        "cps_mins": 180,
        "color": "#68D391",
    },
    "core_sim": {
        "normal_name": "🧪 코어 금고 모의 해킹 (연습)",
        "hard_name": "🧪 코어 금고 모의 해킹 (연습)",
        "key_type": "core",
        "key_cost": 1,
        "hard_only": False,
        "allow_skill": False,
        "digits": 5,
        "max_turns": 6,
        "cps_mins": 135,
        "color": "#90CDF4",
    },
    "core": {
        "normal_name": "👑 중앙은행 코어 금고 해킹",
        "hard_name": "👑 중앙은행 코어 금고 해킹",
        "key_type": "core",
        "key_cost": 2,
        "hard_only": True,
        "allow_skill": True,
        "digits": 5,
        "max_turns": 5,
        "cps_mins": 480,
        "color": "#FFD700",
    },
}

AGENT_HACK_SKILLS = {
    "🔑 첩보": {
        "name": "핀포인트 스캔",
        "cost": 2,
        "desc": "직전 입력 중 찰칵(정위치)한 자리 1곳의 위치와 숫자 확정 공개",
    },
    "🔮 신비": {
        "name": "오라클 역산",
        "cost": 1,
        "desc": "미공개 비밀 메모 1줄 즉시 선행 해독",
    },
    "🧭 탐험": {
        "name": "브루트포스 소거",
        "cost": 1,
        "desc": "정답에 포함되지 않은 오답 숫자 2개 즉시 소거",
    },
    "🤝 사교": {
        "name": "뇌물 백도어",
        "cost": 2,
        "desc": "남은 시도 기회 +1턴 긴급 연장",
    },
}


# 금고 클리어 시 밀수 상자 드롭 확률 (하드 모드에서만). 한 번 굴려서 최대 1개.
# 열쇠를 살 수 있게 바뀌어서 확정 지급 대신 낮은 확률로 차등 지급
VAULT_CRATE_DROPS = {
    "standard": {
        "base":   {"normal": 0.12, "rare": 0.03, "legend": 0.00},
        "genius": {"normal": 0.20, "rare": 0.08, "legend": 0.01},
    },
    "core": {
        "base":   {"normal": 0.20, "rare": 0.10, "legend": 0.04},
        "genius": {"normal": 0.20, "rare": 0.18, "legend": 0.10},
    },
}


def roll_vault_crate(tier_key, is_genius):
    """금고 클리어 상자 추첨. 등급 키("normal"/"rare"/"legend") 또는 None"""
    table = VAULT_CRATE_DROPS.get(tier_key, {}).get("genius" if is_genius else "base")
    if not table:
        return None
    r = random.random()
    acc = 0.0
    for crate in ("legend", "rare", "normal"):
        acc += table.get(crate, 0.0)
        if r < acc:
            return crate
    return None


def format_vault_crate_odds(tier_key, is_genius=False):
    """로비 표시용: '전설 4% · 희귀 10% · 일반 20%' (없으면 빈 문자열)"""
    table = VAULT_CRATE_DROPS.get(tier_key, {}).get("genius" if is_genius else "base", {})
    names = {"legend": "전설", "rare": "희귀", "normal": "일반"}
    parts = [f"{names[k]} {round(table[k] * 100)}%" for k in ("legend", "rare", "normal") if table.get(k)]
    return " · ".join(parts)


def get_vault_tier_name(tier_key, mode="normal"):
    cfg = VAULT_TIERS.get(tier_key, {})
    return cfg.get("hard_name" if mode == "hard" else "normal_name", "")


def generate_vault_clues(secret):
    """정답 숫자 리스트로부터 15종의 다채로운 간결 비밀 메모 생성"""
    n = len(secret)
    initial_clue = f"• 전체 {n}자리 숫자 합은 {sum(secret)}."

    half = n // 2
    front_sum, back_sum = sum(secret[:half]), sum(secret[half:])
    prod_ends = secret[0] * secret[-1]
    span = max(secret) - min(secret)
    min_idx, max_idx = secret.index(
        min(secret)) + 1, secret.index(max(secret)) + 1
    odds = sum(1 for x in secret if x % 2 == 1)
    first_parity = "홀수" if secret[0] % 2 == 1 else "짝수"
    last_parity = "홀수" if secret[-1] % 2 == 1 else "짝수"

    # 임의의 서로 다른 두 자리 (i < j) 추출
    i, j = sorted(random.sample(range(n), k=2))
    pair_sum = secret[i] + secret[j]
    pair_diff = abs(secret[i] - secret[j])
    pair_rel = "큼" if secret[i] > secret[j] else "작음"

    # 임의의 한 자리 k 추출
    k = random.randrange(n)
    k_bound = "5 이상임" if secret[k] >= 5 else "4 이하임"

    # 추가 수열 특성 계산
    has_zero = "0이 포함되어 있음." if 0 in secret else "0은 포함되지 않음."
    big_cnt = sum(1 for x in secret if x >= 7)
    mult3_cnt = sum(1 for x in secret if x % 3 == 0)
    odd_pos_sum = sum(secret[idx] for idx in range(0, n, 2))
    has_adj_seq = any(abs(secret[idx] - secret[idx + 1])
                      == 1 for idx in range(n - 1))
    adj_txt = "인접한 두 자리가 연속된 수인 구간이 있음." if has_adj_seq else "인접한 두 자리가 연속된 수인 구간은 없음."

    pool = [
        f"• 앞 {half}자리(D1~D{half}) 합은 {front_sum}, 나머지 합은 {back_sum}.",
        f"• 첫 번째 숫자와 마지막 숫자의 곱은 {prod_ends}.",
        f"• 최댓값과 최솟값의 차이는 {span}.",
        f"• 최솟값은 {min_idx}번째, 최댓값은 {max_idx}번째 자리에 위치.",
        f"• 홀수는 총 {odds}개, 첫 번째 자리(D1)는 {first_parity}.",
        f"• 마지막 자리(D{n})는 {last_parity}.",
        f"• {i + 1}번째(D{i + 1})와 {j + 1}번째(D{j + 1}) 숫자의 합은 {pair_sum}.",
        f"• {i + 1}번째(D{i + 1})와 {j + 1}번째(D{j + 1}) 숫자의 차이는 {pair_diff}.",
        f"• {i + 1}번째 숫자(D{i + 1})가 {j + 1}번째 숫자(D{j + 1})보다 {pair_rel}.",
        f"• {k + 1}번째 숫자(D{k + 1})는 {k_bound}.",
        f"• 정답에 {has_zero}",
        f"• 7 이상의 큰 숫자가 총 {big_cnt}개 포함됨.",
        f"• 3의 배수(0, 3, 6, 9)가 총 {mult3_cnt}개 포함됨.",
        f"• 홀수 번째 자리들의 합은 {odd_pos_sum}.",
        f"• {adj_txt}",
    ]
    random.shuffle(pool)
    return [initial_clue] + pool[:6]


def evaluate_vault_guess(secret, guess_digits):
    """사용자 입력 검증: 찰칵(위치+숫자 일치), 달그락(숫자만 일치·위치 다름)"""
    charkak = sum(1 for s, g in zip(secret, guess_digits) if s == g)
    secret_set = set(secret)
    dalgrak = sum(1 for s, g in zip(secret, guess_digits)
                  if s != g and g in secret_set)
    return charkak, dalgrak


def execute_agent_hack_skill(session, agent):
    """요원 특기 해킹 스킬 실행 및 결과 반환"""
    tier_cfg = VAULT_TIERS.get(session.get("tier", ""), {})
    if not tier_cfg.get("allow_skill", False):
        return {"status": "skill_disabled"}

    tr = evaluate_agent_traits(agent.get("style", {}))
    spec = tr["specialty"]
    sk_cfg = AGENT_HACK_SKILLS.get(spec)
    if not sk_cfg:
        return {"status": "invalid_skill"}
    if session["ep"] < sk_cfg["cost"]:
        return {"status": "no_ep"}
    secret = session["secret"]

    if spec == "🔑 첩보":
        history = session.get("history", [])
        if not history:
            return {"status": "need_guess"}
        last_guess = history[-1]["digits"]
        matched = [
            i for i, (s, g) in enumerate(zip(secret, last_guess))
            if s == g and i not in session.get("revealed_pos", [])
        ]
        if not matched:
            return {"status": "no_sync_match"}
        pos = random.choice(matched)
        session.setdefault("revealed_pos", []).append(pos)
        session["ep"] -= sk_cfg["cost"]
        msg = f"• [핀포인트 스캔] {pos + 1}번째 자리는 숫자 [{secret[pos]}] 확정."
        session["skill_logs"].append(msg)
        return {"status": "ok", "msg": msg}

    elif spec == "🔮 신비":
        if session["unlocked_clues"] >= len(session["all_clues"]):
            return {"status": "no_more_clues"}
        new_clue = session["all_clues"][session["unlocked_clues"]]
        # 다음 비밀 메모를 미리 공개 (공개 메모 목록에 바로 추가되므로 skill_logs에 같은 줄을 또 넣지 않음)
        session["unlocked_clues"] += 1
        session["ep"] -= sk_cfg["cost"]
        session["skill_logs"].append(
            f"• [오라클 역산] {session['unlocked_clues']}번째 비밀 메모를 미리 해독했습니다.")
        return {"status": "ok", "msg": new_clue}

    elif spec == "🧭 탐험":
        eliminated = set(session.get("eliminated_nums", []))
        candidates = [d for d in range(
            10) if d not in secret and d not in eliminated]
        if not candidates:
            return {"status": "no_candidates"}
        picked = random.sample(candidates, k=min(2, len(candidates)))
        eliminated.update(picked)
        session["eliminated_nums"] = sorted(eliminated)
        session["ep"] -= sk_cfg["cost"]
        msg = f"• [브루트포스 소거] 오답 숫자 제거: {', '.join(map(str, picked))}."
        session["skill_logs"].append(msg)
        return {"status": "ok", "msg": msg}

    elif spec == "🤝 사교":
        session["max_turns"] += 1
        session["ep"] -= sk_cfg["cost"]
        msg = "• [뇌물 백도어] 잠금 지연 성공. 시도 기회 +1턴 연장."
        session["skill_logs"].append(msg)
        return {"status": "ok", "msg": msg}

    return {"status": "invalid_skill"}
