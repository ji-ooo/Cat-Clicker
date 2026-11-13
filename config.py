# config.py

# 구조: "카테고리": {"아이템키": ("한글이름", 가격, 생산력보너스)}
# 가격 규칙: 0 = 기본 지급, 양수 = 상점 구매, -1 = 업적 전용 히든
STYLE_CATALOG = {
    "fur": {
        "cheese": ("치즈", 0, 0.0),
        "gray":   ("회색", 2500, 0.01),
        "cream":  ("크림", 8000, 0.015),
        "white":  ("하양", 15000, 0.02),
        "blue":   ("청회색", 80000, 0.025),
        "choco":  ("초코", 300000, 0.03),
        "black":  ("까망", 5000000, 0.05),
        "gold":   ("황금냥", -1, 0.30),
    },
    "pattern": {
        "none":   ("없음", 0, 0.0),
        "tabby":  ("줄무늬", 50000, 0.02),
        "patch":  ("얼룩", 500000, 0.03),
        "calico": ("삼색", 2000000, 0.04),
        "tuxedo": ("턱시도", 10000000, 0.05),
        "point":  ("샴 포인트", 35000000, 0.07),
        "galaxy": ("우주냥", -1, 0.30),
    },
    "eye": {
        "brown": ("갈색", 0, 0.0),
        "green": ("초록", 5000, 0.01),
        "blue":  ("파랑", 100000, 0.025),
        "gold":  ("호박", 2000000, 0.04),
        "odd":   ("오드아이", 80000000, 0.09),
    },
    "eye_shape": {
        "normal":  ("기본", 0, 0.0),
        "dot":     ("콩알눈", 10000, 0.01),
        "sleepy":  ("졸린눈", 250000, 0.03),
        "sparkle": ("초롱초롱", 1500000000, 0.13),
        "heart":   ("하트눈", -1, 0.15),
        "dollar":  ("돈독눈", -1, 0.30),
    },
    "hat": {
        "none":       ("없음", 0, 0.0),
        "sprout":     ("새싹", 1500000, 0.04),
        "ribbon":     ("리본", 25000000, 0.07),
        "flower":     ("꽃핀", 100000000, 0.09),
        "beanie":     ("털모자", 500000000, 0.12),
        "frog":       ("개구리모자", 1200000000, 0.13),
        "party":      ("고깔모자", 5000000000, 0.15),
        "headphones": ("헤드폰", 20000000000, 0.20),
        "crown":      ("왕관", 50000000000, 0.25),
        "halo":       ("천사링", -1, 0.10),
        "ninja":      ("닌자두건", -1, 0.15),
        "nightcap":   ("수면모자", -1, 0.25),
    },
    "eyewear": {
        "none":       ("없음", 0, 0.0),
        "round":      ("동글안경", 40000000, 0.08),
        "monocle":    ("외알안경", 300000000, 0.11),
        "sunglasses": ("선글라스", 1000000000, 0.13),
        "eyepatch":   ("안대", 4000000000, 0.15),
        "heart":      ("하트안경", 15000000000, 0.18),
        "disguise":   ("변장안경", -1, 0.10),
    },
    "neck": {
        "none":   ("없음", 0, 0.0),
        "bib":    ("턱받이", 3000000, 0.05),
        "bell":   ("방울목걸이", 15000000, 0.06),
        "bowtie": ("나비넥타이", 200000000, 0.10),
        "scarf":  ("목도리", 2500000000, 0.14),
        "tie":    ("넥타이", 8000000000, 0.16),
        "pearl":  ("진주목걸이", 30000000000, 0.22),
        "iou":    ("빚냥 팻말", -1, 0.25),
        "medal":  ("금메달", -1, 0.25),
    },
    "mouth": {
        "none":     ("없음", 0, 0.0),
        "tongue":   ("메롱", 1000000, 0.04),
        "buck":     ("뻐드렁니", 8000000, 0.05),
        "mustache": ("콧수염", 150000000, 0.09),
        "fish":     ("생선 물기", 3500000000, 0.14),
        "churu":    ("츄르 물기", -1, 0.40),
    },
    "sticker": {
        "none":       ("없음", 0, 0.0),
        "bandaid":    ("반창고", 20000, 0.02),
        "sweat":      ("식은땀", 400000, 0.03),
        "star":       ("별 스티커", 60000000, 0.08),
        "paw":        ("젤리 발도장", -1, 0.05),
        "darkcircle": ("다크서클", -1, 0.10),
    },
}

ACHIEVEMENTS = [
    # --- 기존 히든 치장 업적 ---
    {"id": "pet_1k", "category": "쓰다듬기", "name": "손맛 입문",
     "desc": "밤티냥이를 1,000번 쓰다듬기",
     "stat": "pet_count", "goal": 1_000, "reward": ("sticker", "paw")},
    {"id": "pet_5k", "category": "쓰다듬기", "name": "쓰다듬기 장인",
     "desc": "3,000번 쓰다듬기 – 이제 좀 좋아하는 눈치",
     "stat": "pet_count", "goal": 3_000, "reward": ("eye_shape", "heart")},
    {"id": "pet_25k", "category": "쓰다듬기", "name": "닳아서 빛나는 털",
     "desc": "15,000번 쓰다듬기 – 털이 반질반질해짐",
     "stat": "pet_count", "goal": 15_000, "reward": ("fur", "gold")},
    {"id": "gacha_jackpot", "category": "가챠", "name": "인생은 한 방",
     "desc": "100% 올인 잭팟(3배)으로 한 번에 1T 이상 획득",
     "stat": "gacha_allin_jackpot", "goal": 1, "reward": ("eye_shape", "dollar")},
    {"id": "gacha_lose5", "category": "가챠", "name": "꽝의 신",
     "desc": "가챠 5연속 실패(0.25배) 달성",
     "stat": "gacha_lose_streak_max", "goal": 5, "reward": ("sticker", "darkcircle")},
    {"id": "gacha_debt", "category": "가챠", "name": "개미지옥",
     "desc": "가챠로 잃은 츄르 누적 500B",
     "stat": "gacha_total_lost", "goal": 500_000_000_000, "reward": ("neck", "iou")},
    {"id": "stealth_100", "category": "스텔스", "name": "투명냥",
     "desc": "스텔스 모드 100번 발동",
     "stat": "stealth_count", "goal": 100, "reward": ("eyewear", "disguise")},
    {"id": "stealth_1h", "category": "스텔스", "name": "칼퇴닌자",
     "desc": "메모장 위장 화면에 누적 1시간 머무르기",
     "stat": "stealth_seconds", "goal": 3_600, "reward": ("hat", "ninja")},
    {"id": "tray_8h", "category": "스텔스", "name": "출근은 했습니다",
     "desc": "메모장 위장 화면에 누적 8시간 머무르기",
     "stat": "stealth_seconds", "goal": 8 * 3_600, "reward": ("hat", "nightcap")},
    {"id": "rebirth_1", "category": "환생", "name": "다시 태어난 냥",
     "desc": "첫 환생 달성",
     "stat": "rebirth_count", "goal": 1, "reward": ("hat", "halo")},
    {"id": "rebirth_6", "category": "환생", "name": "윤회의 굴레",
     "desc": "환생 6회 달성",
     "stat": "rebirth_count", "goal": 6, "reward": ("pattern", "galaxy")},
    {"id": "churu_1t", "category": "생산", "name": "츄르 재벌",
     "desc": "누적 츄르 100T 생산",
     "stat": "total_churu", "goal": 100_000_000_000_000, "reward": ("mouth", "churu")},
    {"id": "boutique_15", "category": "수집", "name": "패셔니스타",
     "desc": "부티크 유료 아이템 25종 구매",
     "stat": "boutique_bought", "goal": 25, "reward": ("neck", "medal")},

    # --- 신규 영구 보너스 업적 (치장 없음) ---
    {"id": "cat_cheese_100", "category": "고양이 군단", "name": "초보 캣맘",
     "desc": "치즈 아깽이 100마리 보유",
     "stat": "cat_cheese_count", "goal": 100, "reward": ("stat_bonus", "prod", 0.05, "전체 생산력 +5%")},
    {"id": "cat_samsek_100", "category": "고양이 군단", "name": "삼색이 대가족",
     "desc": "삼색이 고양이 100마리 보유",
     "stat": "cat_samsek_count", "goal": 100, "reward": ("stat_bonus", "prod", 0.10, "전체 생산력 +10%")},
    {"id": "cat_black_100", "category": "고양이 군단", "name": "네로 군단",
     "desc": "까만 뚱냥이 100마리 보유",
     "stat": "cat_black_count", "goal": 100, "reward": ("stat_bonus", "prod", 0.15, "전체 생산력 +15%")},
    {"id": "cat_total_500", "category": "고양이 군단", "name": "고양이 왕국 건국",
     "desc": "모든 고양이 총합 500마리 보유",
     "stat": "cat_total_count", "goal": 500, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},

    {"id": "upg_click_50", "category": "업그레이드", "name": "강철 손목",
     "desc": "장갑 + 마사지기 업그레이드 합산 50Lv 달성",
     "stat": "click_upg_level", "goal": 50, "reward": ("stat_bonus", "click", 0.25, "클릭 파워 +25%")},
    {"id": "upg_overtime_max", "category": "업그레이드", "name": "월급루팡 마스터",
     "desc": "커피 믹스 야근 모드 만렙(30Lv) 달성",
     "stat": "overtime_level", "goal": 30, "reward": ("stat_bonus", "stealth", 0.25, "스텔스 효율 +25%")},
    {"id": "upg_feeder_max", "category": "업그레이드", "name": "완벽한 자동화",
     "desc": "자동 급식기 타이머 만렙(20Lv) 달성",
     "stat": "feeder_level", "goal": 20, "reward": ("stat_bonus", "tray", 0.25, "트레이 효율 +25%")},

    {"id": "gacha_bail_1", "category": "가챠", "name": "전과자의 귀환",
     "desc": "저주 페널티 후 보석금 납부 1회 달성",
     "stat": "bail_paid_count", "goal": 1, "reward": ("stat_bonus", "gacha", 0.10, "가챠 당첨 배당 +10%")},
    {"id": "gacha_bankrupt_1", "category": "가챠", "name": "밑바닥의 깨달음",
     "desc": "가챠 페널티로 전 재산 파산 1회 경험",
     "stat": "bankrupt_count", "goal": 1, "reward": ("stat_bonus", "gacha", 0.15, "가챠 당첨 배당 +15%")},

    {"id": "cat_renamed", "category": "생활", "name": "개명 신청",
     "desc": "고양이 이름을 기본 이름에서 변경하기",
     "stat": "renamed_count", "goal": 1, "reward": ("stat_bonus", "click", 0.05, "클릭 파워 +5%")},
    {"id": "stealth_shop_100", "category": "스텔스", "name": "장바구니 큰손",
     "desc": "스텔스 모드에서 위장 품목 누적 100회 구매",
     "stat": "stealth_buy_count", "goal": 100, "reward": ("stat_bonus", "prod", 0.10, "전체 생산력 +10%")},
]

HIDDEN_ITEMS = {ach["reward"]
                for ach in ACHIEVEMENTS if len(ach["reward"]) == 2}


def is_hidden(slot, value):
    return (slot, value) in HIDDEN_ITEMS


REBIRTH_MILESTONES = [
    {"req_churu": 1000, "bonus": 1.00, "desc": "1단계: 츄르 1천 개 (생산력 총 2배)"},
    {"req_churu": 50000, "bonus": 3.00, "desc": "2단계: 츄르 5만 개 (생산력 총 4배)"},
    {"req_churu": 1000000, "bonus": 9.00, "desc": "3단계: 츄르 1백만 개 (생산력 총 10배)"},
    {"req_churu": 25000000, "bonus": 24.00,
        "desc": "4단계: 츄르 2.5천만 개 (생산력 총 25배)"},
    {"req_churu": 500000000, "bonus": 99.00,
        "desc": "5단계: 츄르 5억 개 (생산력 총 100배)"},
    {"req_churu": 10000000000, "bonus": 299.00,
        "desc": "6단계: 츄르 100억 개 (생산력 총 300배)"},
    {"req_churu": 250000000000, "bonus": 999.00,
        "desc": "7단계: 츄르 2.5천억 개 (생산력 총 1,000배)"},
    {"req_churu": 5000000000000, "bonus": 2999.00,
        "desc": "8단계: 츄르 5조 개 (생산력 총 3,000배)"},
    {"req_churu": 100000000000000, "bonus": 9999.00,
        "desc": "9단계: 츄르 100조 개 (생산력 총 10,000배)"},
    {"req_churu": 999999999999999, "bonus": 49999.00,
        "desc": "10단계: 고양이 신 등극 (생산력 총 50,000배)"},
]

INITIAL_CATS = {
    "cheese": {"name": "치즈 아깽이 🧀", "base_cost": 15, "cps": 1, "cost_multiplier": 1.12},
    "samsek": {"name": "삼색이 고양이 🐾", "base_cost": 100, "cps": 8, "cost_multiplier": 1.20},
    "black": {"name": "까만 뚱냥이 🖤", "base_cost": 500, "cps": 50, "cost_multiplier": 1.28},
}

INITIAL_UPGRADES = {
    "glove": {
        "name": "말랑 젤리 장갑 🧤", "base_cost": 50, "power_add": 1,
        "cost_multiplier": 2.0, "max_level": None, "keep_on_rebirth": False,
        "hint": "클릭 파워 +1 증가"
    },
    "massage": {
        "name": "고급 마사지기 💆", "base_cost": 300, "power_add": 5,
        "cost_multiplier": 2.0, "max_level": None, "keep_on_rebirth": False,
        "hint": "클릭 파워 +5 증가"
    },
    "overtime": {
        "name": "커피 믹스 야근 모드 ☕", "base_cost": 5000,
        "cost_multiplier": 2.3, "max_level": 30, "keep_on_rebirth": True,
        "hint": "스텔스 효율 +2% (10Lv마다 +10%, 영구 유지)"
    },
    "feeder": {
        "name": "자동 급식기 타이머 ⏲️", "base_cost": 25000,
        "cost_multiplier": 2.6, "max_level": 20, "keep_on_rebirth": True,
        "hint": "트레이 효율 +3% (10Lv마다 +15%, 영구 유지)"
    },
    "catnip": {
        "name": "최고급 캣닙 재배단지 🌿", "base_cost": 50000,
        "cps_multiplier_add": 0.05, "cost_multiplier": 2.2, "max_level": None,
        "keep_on_rebirth": True,
        "hint": "CPS +5% (5Lv마다 +20%, 영구 유지)"
    },
}

CAT_MILESTONES = [(10, 2), (25, 4), (50, 10), (100, 25), (200, 100)]
BAIL_COST_RATIO = 0.30
XOR_SECRET_KEY = 0x5A

GACHA_OUTCOMES = [
    (5.0,  "jackpot", 3.0),   # 5.0%  (0.0 ~ 5.0)
    (45.0, "win",     1.5),   # 40.0% (5.0 ~ 45.0)
    (65.0, "draw",    1.0),   # 20.0% (45.0 ~ 65.0)
    (99.4, "lose",    0.25),  # 34.4% (65.0 ~ 99.4)
    (100.0, "penalty", 0.0),  # 0.6%  (99.4 ~ 100.0)
]
GACHA_PENALTY_MIN_RATIO = 0.50  # 고액 베팅 페널티 발동 기준 (50% 이상)
MAX_CHURU = 1_000_000_000_000_000
