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
        "dollar":  ("돈독눈", -1, 0.15),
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
        "darkcircle": ("다크서클", -1, 0.30),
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
     "stat": "gacha_lose_streak", "goal": 5, "reward": ("sticker", "darkcircle")},
    {"id": "gacha_debt", "category": "가챠", "name": "개미지옥", "secret": True,
     "desc": "가챠로 잃은 츄르 누적 500B",
     "stat": "gacha_total_lost", "goal": 500_000_000_000, "reward": ("neck", "iou")},
    {"id": "stealth_100", "category": "스텔스", "name": "투명냥", "secret": True,
     "desc": "스텔스 모드 100번 발동",
     "stat": "stealth_count", "goal": 100, "reward": ("eyewear", "disguise")},
    {"id": "stealth_1h", "category": "스텔스", "name": "칼퇴닌자",
     "desc": "메모장 위장 화면에 누적 1시간 머무르기",
     "stat": "stealth_seconds", "goal": 3_600, "reward": ("hat", "ninja")},
    {"id": "tray_8h", "category": "스텔스", "name": "출근은 했습니다", "secret": True,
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
    {"id": "cat_total_444", "category": "고양이 군단", "name": "불길한 고양이 군단 444",
     "desc": "모든 고양이 총합 444마리 보유 – 왠지 불길하지만 압도적이다냥!",
     "stat": "cat_total_count", "goal": 444, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},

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
    {"id": "gacha_bankrupt_1", "category": "가챠", "name": "밑바닥의 깨달음", "secret": True,
     "desc": "보유 츄르 100% 올인 베팅으로 실패(0.25배) 경험",
     "stat": "allin_lose_count", "goal": 1, "reward": ("stat_bonus", "gacha", 0.20, "가챠 당첨 배당 +20%")},
    {"id": "gacha_demoted_1", "category": "가챠", "name": "욕심은 금물이다냥", "secret": True,
     "desc": "저주 상태에서 고액 베팅 페널티로 환생 1단계 영구 강등 경험",
     "stat": "demoted_count", "goal": 1, "reward": ("stat_bonus", "prod", 0.50, "전체 생산력 +50%")},

    {"id": "cat_renamed", "category": "생활", "name": "개명 신청", "secret": True,
     "desc": "고양이 이름을 기본 이름에서 변경하기",
     "stat": "renamed_count", "goal": 1, "reward": ("stat_bonus", "click", 0.05, "클릭 파워 +5%")},
    {"id": "stealth_shop_100", "category": "스텔스", "name": "장바구니 큰손",
     "desc": "스텔스 모드에서 위장 품목 누적 100회 구매",
     "stat": "stealth_buy_count", "goal": 100, "reward": ("stat_bonus", "prod", 0.10, "전체 생산력 +10%")},

    {"id": "attend_3", "category": "출석", "name": "작심삼일 돌파",
     "desc": "연속 3일 출석 달성 (메인 화면 진입 기준)",
     "stat": "attendance_streak", "goal": 3, "reward": ("stat_bonus", "prod", 0.05, "전체 생산력 +5%")},
    {"id": "attend_7", "category": "출석", "name": "주간 개근 집사",
     "desc": "연속 7일 출석 달성",
     "stat": "attendance_streak", "goal": 7, "reward": ("stat_bonus", "offline", 0.15, "오프라인 효율 +15%")},
    {"id": "attend_30", "category": "출석", "name": "이 구역의 지박령", "secret": True,
     "desc": "연속 30일 출석 달성",
     "stat": "attendance_streak", "goal": 30, "reward": ("stat_bonus", "prod", 0.30, "전체 생산력 +30%")},
    {"id": "leave_used_1", "category": "출석", "name": "철벽 방어", "secret": True,
     "desc": "출석 보호권을 사용해 연속 출석 방어하기",
     "stat": "leave_used_count", "goal": 1, "reward": ("stat_bonus", "prod", 0.05, "전체 생산력 +5%")},

    # --- 시즌 2: 자물쇠/금고 업적 (5종) ---
    {"id": "vault_crack_1", "category": "자물쇠/금고", "name": "다이얼의 감각",
     "desc": "실전 간식함 자물쇠 또는 비밀 금고 1회 해제",
     "stat": "vault_cracked", "goal": 1, "reward": ("stat_bonus", "click", 0.15, "클릭 파워 +15%")},
    {"id": "vault_genius_1", "category": "자물쇠/금고", "name": "직감의 달인", "secret": True,
     "desc": "2턴 이내 조기 해제(직감/천재 보너스) 1회 달성",
     "stat": "vault_genius", "goal": 1, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},
    {"id": "vault_crack_10", "category": "자물쇠/금고", "name": "열쇠가 왜 필요해?",
     "desc": "실전 간식함 자물쇠 또는 비밀 금고 누적 10회 해제",
     "stat": "vault_cracked", "goal": 10, "reward": ("stat_bonus", "gacha", 0.15, "가챠 당첨 배당 +15%")},
    {"id": "vault_core_noskill", "category": "자물쇠/금고", "name": "금고털이 마스터", "secret": True,
     "desc": "요원 스킬 사용 없이 중앙은행 코어 금고(5자리) 해독",
     "stat": "core_no_skill_cracked", "goal": 1, "reward": ("stat_bonus", "prod", 0.30, "전체 생산력 +30%")},
    {"id": "vault_fail_10", "category": "자물쇠/금고", "name": "동네 바보 고양이", "secret": True,
     "desc": "자물쇠/금고 추리 누적 10회 실패",
     "stat": "vault_failed", "goal": 10, "reward": ("stat_bonus", "click", 0.15, "클릭 파워 +15%")},

    # --- 시즌 2: 비밀 아지트 업적 (7종) ---
    {"id": "agit_enter_1", "category": "비밀 아지트", "name": "비밀 기지 입성", "secret": True,
     "desc": "첫 졸업 달성 및 말랑 비밀 아지트 개방",
     "stat": "graduate_count", "goal": 1, "reward": ("stat_bonus", "prod", 0.15, "전체 생산력 +15%")},
    {"id": "agit_grad_3", "category": "비밀 아지트", "name": "정예 요원단 완성", "secret": True,
     "desc": "졸업 요원 3명 달성 (현장 3슬롯 완편)",
     "stat": "graduate_count", "goal": 3, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},
    {"id": "agit_mission_15", "category": "비밀 아지트", "name": "베테랑 작전 국장",
     "desc": "비밀 작전 파견 누적 15회 완료",
     "stat": "missions_completed", "goal": 15, "reward": ("stat_bonus", "offline", 0.15, "오프라인 효율 +15%")},
    {"id": "agit_rainbow_1", "category": "비밀 아지트", "name": "무지개 특공대",
     "desc": "서로 다른 털색 3인 소대(무지개 위장조)로 작전 1회 완료",
     "stat": "rainbow_squad_done", "goal": 1, "reward": ("stat_bonus", "prod", 0.15, "전체 생산력 +15%")},
    {"id": "agit_churu_10t", "category": "비밀 아지트", "name": "억만장자 아지트", "secret": True,
     "desc": "비밀 아지트(하드 모드) 누적 생산량 10T 달성",
     "stat": "hard_total_churu", "goal": 10_000_000_000_000, "reward": ("stat_bonus", "prod", 0.35, "전체 생산력 +35%")},
    {"id": "agit_switch_30", "category": "비밀 아지트", "name": "집사와 요원의 이중생활", "secret": True,
     "desc": "집(노말) ↔ 비밀 아지트(하드) 모드 전환 누적 30회",
     "stat": "mode_switch_count", "goal": 30, "reward": ("stat_bonus", "prod", 0.15, "전체 생산력 +15%")},

    # --- 시즌 2: 유물/스킬 업적 (6종) ---
    {"id": "sp_first", "category": "유물/스킬", "name": "잠재력 개화",
     "desc": "공용 스킬 포인트 첫 획득",
     "stat": "total_sp_earned", "goal": 1, "reward": ("stat_bonus", "prod", 0.10, "전체 생산력 +10%")},
    {"id": "crate_appraise_10", "category": "유물/스킬", "name": "위험한 감정사",
     "desc": "밀수 상자 감정 누적 10회 정산 완료",
     "stat": "crate_appraised", "goal": 10, "reward": ("stat_bonus", "stealth", 0.15, "스텔스 효율 +15%")},
    {"id": "relic_collect_4", "category": "유물/스킬", "name": "고대 유물 수집가",
     "desc": "서로 다른 비밀 유물 4종 이상 발견",
     "stat": "relics_discovered", "goal": 4, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},
    {"id": "relic_collect_8", "category": "유물/스킬", "name": "고대 유물의 주인", "secret": True,
     "desc": "비밀 유물 8종 전종 수집 완료",
     "stat": "relics_discovered", "goal": 8, "reward": ("stat_bonus", "prod", 0.40, "전체 생산력 +40%")},
    {"id": "relic_max_1", "category": "유물/스킬", "name": "연금술사의 손길", "secret": True,
     "desc": "아무 비밀 유물이나 최고 레벨(Lv.5) 달성",
     "stat": "relic_max_lv", "goal": 1, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},

    # --- 시즌 2: 기존 카테고리 보강 (3종) ---
    {"id": "boutique_40", "category": "수집", "name": "풀세트 컬렉터", "secret": True,
     "desc": "부티크 유료/히든 꾸미기 아이템 누적 40종 수집",
     "stat": "boutique_bought", "goal": 40, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},
    {"id": "upg_catnip_20", "category": "업그레이드", "name": "전설의 캣닙 농장주",
     "desc": "최고급 캣닙 재배단지 20Lv 달성",
     "stat": "catnip_level", "goal": 20, "reward": ("stat_bonus", "prod", 0.20, "전체 생산력 +20%")},
    {"id": "cat_renamed_10", "category": "생활", "name": "고양이한테 개명이라니 멍!", "secret": True,
     "desc": "고양이 이름을 10번 변경하기",
     "stat": "renamed_count", "goal": 10, "reward": ("stat_bonus", "prod", 0.10, "전체 생산력 +10%")},
    {"id": "stealth_type_3k", "category": "스텔스", "name": "오늘도 열일 중입니다",
     "desc": "메모장 위장 화면에서 키보드 누적 3,000타 입력",
     "stat": "stealth_typing_count", "goal": 3000, "reward": ("stat_bonus", "stealth", 0.15, "스텔스 효율 +15%")},
    {"id": "stealth_type_10k", "category": "스텔스", "name": "급격히 빨라진 타자소리의 진실", "secret": True,
     "desc": "메모장 위장 화면에서 키보드 누적 10,000타 입력",
     "stat": "stealth_typing_count", "goal": 10000, "reward": ("stat_bonus", "prod", 0.25, "전체 생산력 +25%")},
]

HIDDEN_ITEMS = {ach["reward"]
                for ach in ACHIEVEMENTS if len(ach["reward"]) == 2}


def is_hidden(slot, value):
    return (slot, value) in HIDDEN_ITEMS


REBIRTH_MILESTONES = [
    {"req_churu": 1000, "bonus": 1.00,
        "desc": "1단계: 츄르 1천 개 (생산력 총 2배)"},
    {"req_churu": 50000, "bonus": 4.00,
        "desc": "2단계: 츄르 5만 개 (생산력 총 5배)"},
    {"req_churu": 1000000, "bonus": 11.00,
        "desc": "3단계: 츄르 1백만 개 (생산력 총 12배)"},
    {"req_churu": 25000000, "bonus": 24.00,
        "desc": "4단계: 츄르 2.5천만 개 (생산력 총 25배)"},
    {"req_churu": 500000000, "bonus": 49.00,
        "desc": "5단계: 츄르 5억 개 (생산력 총 50배)"},
    {"req_churu": 10000000000, "bonus": 89.00,
        "desc": "6단계: 츄르 100억 개 (생산력 총 90배)"},
    {"req_churu": 250000000000, "bonus": 149.00,
        "desc": "7단계: 츄르 2.5천억 개 (생산력 총 150배)"},
    {"req_churu": 5000000000000, "bonus": 229.00,
        "desc": "8단계: 츄르 5조 개 (생산력 총 230배)"},
    {"req_churu": 100000000000000, "bonus": 319.00,
        "desc": "9단계: 츄르 100조 개 (생산력 총 320배)"},
    {"req_churu": 999999999999999, "bonus": 449.00,
        "desc": "10단계: 츄르 1천조 개 - 고양이 신 등극 (생산력 총 450배)"},
    # --- 11단계부터: 비밀 아지트(하드) 전용 확장 단계 (노말은 10단계에서 졸업) ---
    {"req_churu": 2.5e16, "bonus": 649.00,
        "desc": "11단계: 츄르 2.5경 개 (생산력 총 650배)"},
    {"req_churu": 5e17, "bonus": 899.00,
        "desc": "12단계: 츄르 50경 개 (생산력 총 900배)"},
    {"req_churu": 1e19, "bonus": 1249.00,
        "desc": "13단계: 츄르 1천경 개 (생산력 총 1,250배)"},
    {"req_churu": 2.5e20, "bonus": 1699.00,
        "desc": "14단계: 츄르 2.5해 개 (생산력 총 1,700배)"},
    {"req_churu": 5e21, "bonus": 2299.00,
        "desc": "15단계: 츄르 50해 개 (생산력 총 2,300배)"},
    {"req_churu": 1e23, "bonus": 3099.00,
        "desc": "16단계: 츄르 1천해 개 (생산력 총 3,100배)"},
    {"req_churu": 2.5e24, "bonus": 4199.00,
        "desc": "17단계: 츄르 2.5자 개 (생산력 총 4,200배)"},
    {"req_churu": 5e25, "bonus": 5599.00,
        "desc": "18단계: 츄르 50자 개 (생산력 총 5,600배)"},
    {"req_churu": 1e27, "bonus": 7499.00,
        "desc": "19단계: 츄르 1천자 개 (생산력 총 7,500배)"},
    {"req_churu": 2.5e28, "bonus": 9999.00,
        "desc": "20단계: 츄르 2.5양 개 - 아지트 전설 (생산력 총 10,000배)"},
]

# 노말(집)은 이 단계에서 졸업. 그 위 단계는 하드(아지트) 전용
NORMAL_MAX_TIER = 10


INITIAL_CATS = {
    "cheese": {"name": "치즈 아깽이 🧀", "base_cost": 15, "cps": 1, "cost_multiplier": 1.12},
    "samsek": {"name": "삼색이 고양이 🐾", "base_cost": 100, "cps": 8, "cost_multiplier": 1.20},
    "black": {"name": "까만 뚱냥이 🖤", "base_cost": 500, "cps": 50, "cost_multiplier": 1.27},
}

INITIAL_UPGRADES = {
    "glove": {
        "name": "말랑 젤리 장갑 🧤", "base_cost": 50, "power_add": 1,
        "cost_multiplier": 1.65, "max_level": 50, "keep_on_rebirth": True,
        "hint": "클릭 파워 +1 (10Lv마다 증폭, 환생 시 유지)"
    },
    "massage": {
        "name": "고급 마사지기 💆", "base_cost": 300, "power_add": 5,
        "cost_multiplier": 1.70, "max_level": 50, "keep_on_rebirth": True,
        "hint": "클릭 파워 +5 (10Lv마다 증폭, 환생 시 유지)"
    },
    "overtime": {
        "name": "커피 믹스 야근 모드 ☕", "base_cost": 5000,
        "cost_multiplier": 2.3, "max_level": 30, "keep_on_rebirth": True,
        "hint": "스텔스 효율 +2% (10Lv마다 +10%, 환생 시 유지)"
    },
    "feeder": {
        "name": "자동 급식기 타이머 ⏲️", "base_cost": 25000,
        "cost_multiplier": 2.6, "max_level": 20, "keep_on_rebirth": True,
        "hint": "트레이 효율 +3% (10Lv마다 +15%, 환생 시 유지)"
    },
    "catnip": {
        "name": "최고급 캣닙 재배단지 🌿", "base_cost": 50000,
        "cps_multiplier_add": 0.05, "cost_multiplier": 2.2, "max_level": None,
        "keep_on_rebirth": True,
        "hint": "CPS +5% (5Lv마다 +25%, 환생 시 유지)"
    },
}

CAT_MILESTONE_STEP = 10

XOR_SECRET_KEY = 0x5A

CLICK_UPG_MILESTONES = [(10, 4), (20, 12), (30, 30), (40, 65), (50, 120)]
CLICK_SYNERGY_STEP = 10      # 합산 몇 레벨마다 보너스를 줄지
CLICK_SYNERGY_BONUS = 0.30   # 구간당 추가 배율 (+30%)

GACHA_OUTCOMES = [
    (5.0,  "jackpot", 3.0),   # 5.0%  (0.0 ~ 5.0)
    (45.0, "win",     1.5),   # 40.0% (5.0 ~ 45.0)
    (65.0, "draw",    1.0),   # 20.0% (45.0 ~ 65.0)
    (99.4, "lose",    0.25),  # 34.4% (65.0 ~ 99.4)
    (100.0, "penalty", 0.0),  # 0.6%  (99.4 ~ 100.0)
]
GACHA_PENALTY_MIN_RATIO = 0.35  # 고액 베팅 페널티 발동 기준 (50% 이상)
BAIL_COST_RATIO = 0.30
# 보유 츄르 상한: 노말(집)은 기존 1000T(=1Qa) 유지, 하드(아지트)는 확장 단계용으로 1Dc
NORMAL_MAX_CHURU = 10 ** 15
HARD_MAX_CHURU = 10 ** 33
MAX_CHURU = HARD_MAX_CHURU  # 전체 최댓값 (모드별 상한은 GameData.get_max_churu)

# --- 하드모드(비밀 아지트) 밸런스 ---
HARD_INCOME_MULT = 0.15        # 하드 CPS·클릭 수입 배율 (노말 대비 약 1/6.7)
HARD_MISSION_SLOT_MULT = 0.5   # 현장 배치 요원이 작전 파견(겸직) 중일 때 그 슬롯 생산 배율

SLOT_NAMES = {
    "fur": "털색",
    "pattern": "무늬",
    "eye": "눈색",
    "eye_shape": "눈모양",
    "hat": "모자",
    "eyewear": "안경",
    "neck": "목장식",
    "mouth": "입",
    "sticker": "스티커",
}

HIDDEN_ITEM_ACHIEVEMENTS = {
    ach["reward"]: ach
    for ach in ACHIEVEMENTS
    if len(ach["reward"]) == 2
}

INITIAL_LEAVE_TICKETS = 2
MAX_LEAVE_TICKETS = 5
WEEKDAY_LEAVE_STEP = 3

DAILY_CHURU_MINUTES = [(50, 3), (85, 5), (100, 10)]
SPECIAL_TICKET_CHANCE = 0.10
BONUS_GACHA_MINUTES = 10


def format_achievement_reward(ach, short=False):
    rew = ach["reward"]
    if len(rew) >= 4:
        return rew[3]
    if len(rew) == 2:
        slot, ikey = rew
        slot_kor = SLOT_NAMES.get(slot, slot)
        item_name, _, item_bonus = STYLE_CATALOG[slot][ikey]
        if short:
            return f"[{slot_kor}] {item_name}"
        bonus_pct = int(round(item_bonus * 100))
        return f"히든 치장 [{slot_kor}] {item_name} (생산력 +{bonus_pct}%)"
    return "히든 파츠" if short else "히든 꾸미기 파츠"

# --- 시즌 2: 공용 환생 스킬 트리 ---


FIRST_GRADUATE_SP_REWARD = 3

# 구조: 계열키 -> 계열명, 설명, 스킬 목록(티어 1 -> 4 선행 조건 연결)
# costs : 레벨별 필요 SP (갈수록 비싸짐) / values : 레벨별 누적 효과 (갈수록 많이 오름)
# fmt   : 화면 표시 형식 (pct: +12% / pctp: +5%p / minus: -3% / hours: +1시간)
SKILL_COSTS_T1 = [1, 1, 1, 2, 2]
SKILL_COSTS_T2 = [1, 1, 2, 2, 3]
SKILL_COSTS_T3 = [2, 2, 3, 3, 4]
SKILL_COSTS_T4 = [3, 3, 4, 5, 5]

# 비활성 모드(지금 플레이하지 않는 집/아지트) 백그라운드 생산 효율 (기존 기본 50% + 스킬 → 75% 고정)
INACTIVE_MODE_EFF = 0.75

# 작전 보상 열쇠가 보유 한도를 넘으면 넘친 1개당 하드 열쇠 가격의 이 비율만큼 츄르로 환급
KEY_OVERFLOW_REFUND_RATIO = 0.50

REBIRTH_SKILL_TREE = {
    "system": {
        "title": "⚙️ 운영 / 시스템",
        "desc": "금고·파견·유물 등 시스템 보상 강화 및 전체 생산량 증가",
        "skills": [
            {
                "id": "sy_vault_bonus",
                "name": "금고 보상 보너스",
                "req": None,
                "costs": SKILL_COSTS_T1,
                "values": [0.06, 0.15, 0.27, 0.42, 0.60],
                "fmt": "pct",
                "desc": "금고 클리어 츄르 보상 증가 (최대 +60%)",
            },
            {
                "id": "sy_fast_dispatch",
                "name": "신속 파견",
                "req": ("sy_vault_bonus", 2),
                "costs": SKILL_COSTS_T2,
                "values": [0.03, 0.06, 0.11, 0.17, 0.25],
                "fmt": "minus",
                "desc": "비밀 작전 소요 시간 감소 (최대 -25%)",
            },
            {
                "id": "sy_relic_lab",
                "name": "유물 연구소",
                "req": ("sy_fast_dispatch", 2),
                "costs": SKILL_COSTS_T3,
                "values": [0.02, 0.05, 0.09, 0.14, 0.20],
                "fmt": "pctp",
                "desc": "유물 강화 성공률 증가 (최대 +20%p)",
            },
            {
                "id": "st_overdrive",
                "name": "그림자 배당금",
                "req": ("sy_relic_lab", 2),
                "costs": SKILL_COSTS_T4,
                "values": [0.09, 0.22, 0.40, 0.63, 0.90],
                "fmt": "pct",
                "desc": "노말·하드 전체 초당 생산량(CPS) 증가 (최대 +90%)",
            },
        ],
    },
    "active": {
        "title": "👆 쓰다듬기 / 액티브",
        "desc": "직접 클릭 파워·크리티컬 및 영입 비용 절감",
        "skills": [
            {
                "id": "ac_power",
                "name": "황금 젤리 손길",
                "req": None,
                "costs": SKILL_COSTS_T1,
                "values": [0.12, 0.30, 0.54, 0.84, 1.20],
                "fmt": "pct",
                "desc": "최종 클릭 파워 증가 (최대 +120%)",
            },
            {
                "id": "ac_discount",
                "name": "단골 집사 협상",
                "req": ("ac_power", 2),
                "costs": SKILL_COSTS_T2,
                "values": [0.02, 0.05, 0.09, 0.14, 0.20],
                "fmt": "minus",
                "desc": "고양이 및 아지트 요원 영입 비용 감소 (최대 -20%)",
            },
            {
                "id": "ac_cps_link",
                "name": "박자 맞추기",
                "req": ("ac_discount", 2),
                "costs": SKILL_COSTS_T3,
                "values": [0.01, 0.03, 0.05, 0.08, 0.12],
                "fmt": "pct",
                "desc": "쓰다듬을 때마다 현재 CPS의 일정 비율만큼 추가 츄르 (최대 12%)",
            },
            {
                "id": "ac_crit",
                "name": "초집중 궁극의 쓰다듬기",
                "req": ("ac_cps_link", 2),
                "costs": SKILL_COSTS_T4,
                "values": [0.02, 0.04, 0.08, 0.12, 0.18],
                "fmt": "pct",
                "desc": "클릭 시 일정 확률로 5배 크리티컬 츄르 (최대 18%)",
            },
        ],
    },
    "gacha": {
        "title": "🎰 가챠 / 보급",
        "desc": "룰렛 배당·위험 완화 및 출석·오프라인 보급 강화",
        "skills": [
            {
                "id": "ga_payout",
                "name": "황금 룰렛 개조",
                "req": None,
                "costs": SKILL_COSTS_T1,
                "values": [0.05, 0.12, 0.22, 0.34, 0.48],
                "fmt": "pctp",
                "desc": "가챠 대박(3배)·성공(1.5배) 배당률 증가 (최대 +48%p)",
            },
            {
                "id": "ga_shield",
                "name": "리스크 헷징",
                "req": ("ga_payout", 2),
                "costs": SKILL_COSTS_T2,
                "values": [0.10, 0.20, 0.35, 0.55, 0.75],
                "fmt": "minus",
                "desc": "고액 베팅 시 극악 페널티 발동 확률 감소 (최대 -75%)",
            },
            {
                "id": "ga_offline_cap",
                "name": "대형 츄르 창고",
                "req": ("ga_shield", 2),
                "costs": SKILL_COSTS_T3[:4],
                "values": [1.0, 2.0, 3.0, 4.0],
                "fmt": "hours",
                "desc": "부재중 오프라인 보상 최대 누적 시간 증가 (8h → 12h)",
            },
            {
                "id": "ga_daily_boost",
                "name": "VIP 보급 계약",
                "req": ("ga_offline_cap", 2),
                "costs": SKILL_COSTS_T4,
                "values": [0.12, 0.30, 0.54, 0.84, 1.20],
                "fmt": "pct",
                "desc": "일일 출석 간식비 보상 증가 (최대 +120%)",
            },
        ],
    },
}

for _branch in REBIRTH_SKILL_TREE.values():
    for _sk in _branch["skills"]:
        _sk["max_lv"] = len(_sk["costs"])

# 스킬 개편(레벨별 비용) 이전 세이브의 레벨당 고정 비용. 1회 전액 환급 계산용
LEGACY_SKILL_COSTS = {
    "st_dual_sync": 1, "st_stealth_cap": 1, "st_tray_cap": 2, "st_overdrive": 3,
    "ac_power": 1, "ac_discount": 1, "ac_cps_link": 2, "ac_crit": 3,
    "ga_payout": 1, "ga_shield": 1, "ga_offline_cap": 2, "ga_daily_boost": 3,
}


def format_skill_value(sk, value):
    """스킬 효과 수치를 화면용 문자열로 (예: +12%, -3%, +5%p, +1시간)"""
    fmt = sk.get("fmt", "pct")
    if fmt == "hours":
        return f"+{value:g}시간"
    pct = round(value * 100, 1)
    pct_txt = f"{pct:g}"
    if fmt == "minus":
        return f"-{pct_txt}%"
    if fmt == "pctp":
        return f"+{pct_txt}%p"
    return f"+{pct_txt}%"


SKILL_NODE_MAP = {
    sk["id"]: sk
    for branch in REBIRTH_SKILL_TREE.values()
    for sk in branch["skills"]
}
