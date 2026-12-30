# core/save_manager.py
import json
import os
import shutil
import time
import base64
from datetime import datetime
from config import (
    XOR_SECRET_KEY,
    MAX_CHURU,
    NORMAL_MAX_CHURU,
    HARD_MAX_CHURU,
    MAX_LEAVE_TICKETS,
    INITIAL_LEAVE_TICKETS,
    FIRST_GRADUATE_SP_REWARD,
    SKILL_NODE_MAP,
)


class SaveManager:
    MAX_DAILY_BACKUPS = 5

    def __init__(self, data):
        self.data = data
        self.save_file_path = os.path.join(data.base_path, "save_data.json")
        self.backup_dir = os.path.join(data.base_path, "backups")
        self._save_locked = False

    def _xor_cipher(self, data_str):
        return "".join(chr(ord(c) ^ XOR_SECRET_KEY) for c in data_str)

    def _encode_save(self, json_str):
        xored = self._xor_cipher(json_str)
        return base64.b64encode(xored.encode("utf-8")).decode("ascii")

    def _decode_save(self, raw_str):
        if raw_str.startswith("{"):
            return raw_str
        xored = base64.b64decode(raw_str.encode("ascii")).decode("utf-8")
        return self._xor_cipher(xored)

    def _serialize_mode(self, st):
        return {
            "cat_name": st.cat_name,
            "cat_style": st.cat_style,
            "churu": st.churu,
            "rebirth_tier": st.rebirth_tier,
            "is_cursed": st.is_cursed,
            "cats_count": {k: v["count"] for k, v in st.cats.items()},
            "upgrades_level": {k: v["level"] for k, v in st.upgrades.items()},
            "vault_keys": st.vault_keys,
            "core_keys": st.core_keys,
        }

    def _deserialize_mode(self, st, src):
        st.cat_name = src.get("cat_name", st.cat_name)
        if isinstance(src.get("cat_style"), dict):
            st.cat_style.update(src["cat_style"])
        cap = NORMAL_MAX_CHURU if st.mode_name == "normal" else HARD_MAX_CHURU
        st.churu = min(float(cap), float(src.get("churu", 0.0)))
        st.rebirth_tier = src.get("rebirth_tier", 0)
        st.is_cursed = bool(src.get("is_cursed", False))
        st.vault_keys = int(src.get("vault_keys", 0))
        st.core_keys = int(src.get("core_keys", 0))

        cats_data = src.get("cats_count") or src.get("cats") or {}
        for key, count in cats_data.items():
            if key in st.cats:
                st.cats[key]["count"] = count

        upgs_data = src.get("upgrades_level") or src.get("upgrades") or {}
        for key, level in upgs_data.items():
            if key in st.upgrades:
                st.upgrades[key]["level"] = level

    def save_game(self, force_sync=False):
        if self._save_locked:
            return

        d = self.data
        norm_st = d.modes["normal"]
        save_dict = {
            "active_mode": d.active_mode,
            "graduates": d.graduates,
            "hard_leader_id": d.hard_leader_id,
            "deployed_slots": d.deployed_slots,
            "active_missions": d.active_missions,
            "mission_board": d.mission_board,
            "mystery_crates": d.mystery_crates,
            "relics": d.relics,
            "appraisal_session": d.appraisal_session,
            "vault_session": d.vault_session,
            "hard_balance_v2_applied": d.hard_balance_v2_applied,
            "skill_rework_v1_applied": d.skill_rework_v1_applied,
            "transition_fx_enabled": d.transition_fx_enabled,
            "modes": {
                "normal": self._serialize_mode(norm_st),
                "hard": self._serialize_mode(d.modes["hard"]),
            },
            "skill_points": d.skill_points,
            "skill_levels": d.skill_levels,
            "claimed_rebirth_sp_tiers": d.claimed_rebirth_sp_tiers,
            "first_graduate_sp_claimed": d.first_graduate_sp_claimed,
            "churu": norm_st.churu,
            "rebirth_tier": norm_st.rebirth_tier,
            "is_cursed": norm_st.is_cursed,
            "cat_name": norm_st.cat_name,
            "cats_count": {k: v["count"] for k, v in norm_st.cats.items()},
            "unlocked_styles": d.unlocked_styles,
            "unlocked_achievements": list(d.unlocked_achievements),
            "unseen_achievements": d.unseen_achievements,
            "stats": d.stats,
            "last_save_time": time.time(),
            "last_attend_date": d.last_attend_date,
            "pending_offline_reward": d.pending_offline_reward,
            "leave_tickets": d.leave_tickets,
            "weekday_attend_count": d.weekday_attend_count,
            "corp_cards": d.corp_cards,
            "bonus_gacha_tickets": d.bonus_gacha_tickets,
        }

        try:
            if os.path.exists(self.save_file_path) and os.path.getsize(self.save_file_path) > 10:
                shutil.copy2(self.save_file_path, self.save_file_path + ".bak")
                self._create_daily_snapshot()

            tmp_file = self.save_file_path + ".tmp"
            encoded = self._encode_save(
                json.dumps(save_dict, ensure_ascii=False))
            with open(tmp_file, "w", encoding="utf-8") as f:
                f.write(encoded)
                if force_sync:
                    f.flush()
                    os.fsync(f.fileno())

            os.replace(tmp_file, self.save_file_path)
        except Exception as e:
            print(f"저장 중 오류 발생: {e}")

    def _create_daily_snapshot(self):
        try:
            os.makedirs(self.backup_dir, exist_ok=True)
            today_str = datetime.now().strftime("%Y%m%d")
            daily_path = os.path.join(
                self.backup_dir, f"daily_{today_str}.bak")

            if not os.path.exists(daily_path):
                shutil.copy2(self.save_file_path, daily_path)

            files = sorted(
                f for f in os.listdir(self.backup_dir)
                if f.startswith("daily_") and f.endswith(".bak")
            )
            while len(files) > self.MAX_DAILY_BACKUPS:
                oldest = files.pop(0)
                try:
                    os.remove(os.path.join(self.backup_dir, oldest))
                except Exception:
                    pass
        except Exception as e:
            print(f"일일 백업 생성 오류: {e}")

    def get_backup_list(self):
        results = []
        candidates = []
        cur_mode = getattr(self.data, "active_mode", "normal")

        if os.path.exists(self.backup_dir):
            daily_files = sorted(
                (f for f in os.listdir(self.backup_dir)
                 if f.startswith("daily_") and f.endswith(".bak")),
                reverse=True
            )
            for fname in daily_files:
                date_part = fname[6:14]
                label = f"📅 {date_part[:4]}-{date_part[4:6]}-{date_part[6:8]} 일일 스냅샷"
                candidates.append(
                    (label, os.path.join(self.backup_dir, fname)))

        auto_bak = self.save_file_path + ".bak"
        if os.path.exists(auto_bak):
            candidates.append(("⚡ 직전 자동 저장 백업", auto_bak))

        for label, path in candidates:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    raw = f.read().strip()
                info = json.loads(self._decode_save(raw))
                saved_ts = info.get("last_save_time") or os.path.getmtime(path)
                time_str = datetime.fromtimestamp(
                    saved_ts).strftime("%m/%d %H:%M")

                modes_dict = info.get("modes") or {}
                m_info = modes_dict.get(cur_mode) if isinstance(
                    modes_dict.get(cur_mode), dict) else info

                cats = m_info.get("cats_count") or {}
                total_cats = sum(cats.values()) if isinstance(
                    cats, dict) else 0
                ach_cnt = len(info.get("unlocked_achievements") or [])
                default_name = "아지트 요원" if cur_mode == "hard" else "밤티냥이"

                results.append({
                    "label": label,
                    "path": path,
                    "time_str": time_str,
                    "mode": cur_mode,
                    "cat_name": m_info.get("cat_name", default_name),
                    "rebirth_tier": m_info.get("rebirth_tier", 0),
                    "is_cursed": bool(m_info.get("is_cursed", False)),
                    "churu": float(m_info.get("churu", 0.0)),
                    "total_cats": total_cats,
                    "ach_cnt": ach_cnt,
                })
            except Exception:
                continue

        return results

    def restore_from_backup(self, backup_path):
        if not os.path.exists(backup_path):
            return False
        try:
            if os.path.exists(self.save_file_path):
                os.makedirs(self.backup_dir, exist_ok=True)
                shutil.copy2(
                    self.save_file_path,
                    os.path.join(self.backup_dir, "before_restore.bak")
                )

            if self._try_load_file(backup_path):
                self._save_locked = False
                self.data.save_locked = False
                self.data.pending_offline_reward = None
                self.save_game(force_sync=True)
                return True
        except Exception as e:
            print(f"백업 복구 실패: {e}")
        return False

    def load_game(self):
        self._save_locked = False
        self.data.save_locked = False
        bak_file = self.save_file_path + ".bak"

        if self._try_load_file(self.save_file_path):
            if self.data.hard_reset_notice or self.data.skill_rework_refund:
                self.save_game(force_sync=True)  # 초기화 결과와 적용 표시를 바로 저장
            return

        if os.path.exists(bak_file):
            print("메인 세이브 손상 감지 -> 백업(.bak) 파일에서 복구를 시도합니다.")
            if self._try_load_file(bak_file):
                self.save_game()
                return

        if os.path.exists(self.save_file_path) and os.path.getsize(self.save_file_path) > 0:
            corrupt_backup = f"{self.save_file_path}.corrupt_{int(time.time())}"
            try:
                shutil.copy2(self.save_file_path, corrupt_backup)
            except Exception:
                pass
            self._save_locked = True
            self.data.save_locked = True
            print(f"세이브 파일 손상으로 자동 저장이 잠겼습니다. 원본 격리: {corrupt_backup}")

    def _try_load_file(self, filepath):
        if not os.path.exists(filepath):
            return False
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if not raw:
                return False
            decoded = self._decode_save(raw)
            save_dict = json.loads(decoded)
            if not isinstance(save_dict, dict):
                return False
            self._apply_save_dict(save_dict)
            return True
        except Exception as e:
            print(f"파일 로드 실패 ({filepath}): {e}")
            return False

    def _apply_save_dict(self, save_dict):
        import uuid
        from core.mission_system import generate_mission_board, evaluate_agent_traits

        d = self.data
        if isinstance(save_dict.get("graduates"), list):
            d.graduates = save_dict["graduates"]
            for ag in d.graduates:
                if not ag.get("id"):
                    ag["id"] = uuid.uuid4().hex[:10]
                if not ag.get("specialty"):
                    tr = evaluate_agent_traits(ag.get("style", {}))
                    fur_bonus, spec_name, _ = d.get_fur_agent_info(tr["fur"])
                    ag["fur"] = tr["fur"]
                    ag["specialty"] = spec_name
                    ag["outfit_bonus"] = fur_bonus
                ag.setdefault("missions_done", 0)
                ag.setdefault("restyle_count", 0)

        d.hard_leader_id = save_dict.get("hard_leader_id")
        leader = d.get_hard_leader()
        if leader:
            d.modes["hard"].cat_name = leader["name"]
            d.modes["hard"].cat_style = dict(leader["style"])

        if isinstance(save_dict.get("deployed_slots"), dict):
            for sk in ("cheese", "samsek", "black"):
                aid = save_dict["deployed_slots"].get(sk)
                d.deployed_slots[sk] = aid if d.get_agent_by_id(aid) else None
        else:
            d.deployed_slots = {"cheese": None, "samsek": None, "black": None}
            for idx, sk in enumerate(("cheese", "samsek", "black")):
                if idx < len(d.graduates):
                    d.deployed_slots[sk] = d.graduates[idx]["id"]

        if isinstance(save_dict.get("active_missions"), list):
            d.active_missions = [
                m for m in save_dict["active_missions"]
                if isinstance(m, dict) and m.get("agent_ids")
            ]
        else:
            d.active_missions = []

        if isinstance(save_dict.get("mission_board"), list) and save_dict["mission_board"]:
            d.mission_board = save_dict["mission_board"]
        else:
            d.mission_board = generate_mission_board(4)

        if isinstance(save_dict.get("mystery_crates"), dict):
            for k in ("normal", "rare", "legend"):
                d.mystery_crates[k] = int(
                    save_dict["mystery_crates"].get(k, 0))

        if isinstance(save_dict.get("relics"), dict):
            d.relics = {k: int(v)
                        for k, v in save_dict["relics"].items() if int(v) > 0}
        d.appraisal_session = save_dict.get("appraisal_session", None)
        d.vault_session = save_dict.get("vault_session", None)

        saved_mode = save_dict.get("active_mode", "normal")
        d.active_mode = saved_mode if (
            saved_mode in d.modes and (
                saved_mode == "normal" or len(d.graduates) > 0)
        ) else "normal"

        if isinstance(save_dict.get("modes"), dict):
            for m_key in ("normal", "hard"):
                if isinstance(save_dict["modes"].get(m_key), dict):
                    self._deserialize_mode(
                        d.modes[m_key], save_dict["modes"][m_key])
        else:
            self._deserialize_mode(d.modes["normal"], save_dict)

        # 열쇠가 공용이던 예전 세이브: 최상위 열쇠 개수를 노말 쪽으로 옮김
        normal_src = (save_dict.get("modes") or {}).get("normal", {}) if isinstance(save_dict.get("modes"), dict) else {}
        if "vault_keys" not in normal_src and "vault_keys" in save_dict:
            d.modes["normal"].vault_keys = int(save_dict.get("vault_keys", 0))
            d.modes["normal"].core_keys = int(save_dict.get("core_keys", 0))

        # 하드 밸런스 패치 이전 세이브면 하드 진행을 한 번만 초기화 (적용 여부는 세이브에 기록)
        d.hard_balance_v2_applied = bool(save_dict.get("hard_balance_v2_applied", False))
        d.transition_fx_enabled = bool(save_dict.get("transition_fx_enabled", True))
        if not d.hard_balance_v2_applied:
            d.apply_hard_balance_reset()

        d.skill_points = int(save_dict.get("skill_points", 0))
        # 스킬 개편 이전 세이브면 투자한 SP를 한 번만 전액 환급 (적용 여부는 세이브에 기록)
        d.skill_rework_v1_applied = bool(save_dict.get("skill_rework_v1_applied", False))
        if not d.skill_rework_v1_applied:
            d.apply_skill_rework_refund(save_dict.get("skill_levels"))
        elif isinstance(save_dict.get("skill_levels"), dict):
            for k, v in save_dict["skill_levels"].items():
                if k in d.skill_levels:
                    d.skill_levels[k] = max(0, min(int(v), SKILL_NODE_MAP[k]["max_lv"]))
        d.claimed_rebirth_sp_tiers = list(
            save_dict.get("claimed_rebirth_sp_tiers", []))
        d.first_graduate_sp_claimed = bool(
            save_dict.get("first_graduate_sp_claimed", False))

        for m_key in ("normal", "hard"):
            for t in range(1, d.modes[m_key].rebirth_tier + 1):
                d._grant_rebirth_tier_sp_if_new(m_key, t)
        if len(d.graduates) > 0 and not d.first_graduate_sp_claimed:
            d.first_graduate_sp_claimed = True
            d.skill_points += FIRST_GRADUATE_SP_REWARD

        if isinstance(save_dict.get("unlocked_styles"), dict):
            for k, v in save_dict["unlocked_styles"].items():
                if k in d.unlocked_styles and isinstance(v, list):
                    d.unlocked_styles[k] = list(set(d.unlocked_styles[k] + v))
        if isinstance(save_dict.get("unlocked_achievements"), list):
            d.unlocked_achievements = set(save_dict["unlocked_achievements"])
        if isinstance(save_dict.get("unseen_achievements"), list):
            d.unseen_achievements = save_dict["unseen_achievements"]
        if isinstance(save_dict.get("stats"), dict):
            for k, v in save_dict["stats"].items():
                if k in d.stats:
                    d.stats[k] = v

        norm_st = d.modes["normal"]
        if d.stats["rebirth_count"] < norm_st.rebirth_tier:
            d.stats["rebirth_count"] = norm_st.rebirth_tier
        if d.stats["total_churu"] < norm_st.churu:
            d.stats["total_churu"] = norm_st.churu

        d.sync_static_stats()
        d.evaluate_achievements()
        d.calculate_costs_and_stats("normal")
        d.calculate_costs_and_stats("hard")

        d.last_attend_date = save_dict.get("last_attend_date", "")
        d.pending_offline_reward = save_dict.get(
            "pending_offline_reward", None)
        d.leave_tickets = min(
            MAX_LEAVE_TICKETS, int(save_dict.get(
                "leave_tickets", INITIAL_LEAVE_TICKETS))
        )
        d.weekday_attend_count = int(save_dict.get("weekday_attend_count", 0))
        d.corp_cards = min(1, int(save_dict.get("corp_cards", 0)))
        d.bonus_gacha_tickets = min(
            1, int(save_dict.get("bonus_gacha_tickets", 0)))

        last_time = save_dict.get("last_save_time")
        if last_time and d.cps > 0:
            elapsed = time.time() - float(last_time)
            if elapsed >= 180:
                MAX_OFFLINE_SEC = int(
                    (8 + d.get_skill_effect("ga_offline_cap")) * 3600)
                prev_sec = d.pending_offline_reward["seconds"] if d.pending_offline_reward else 0
                prev_churu = d.pending_offline_reward["churu"] if d.pending_offline_reward else 0.0

                add_sec = min(elapsed, max(0, MAX_OFFLINE_SEC - prev_sec))
                if add_sec > 0:
                    earned = round(d.cps * add_sec *
                                   d.get_offline_efficiency(), 2)
                    if earned > 0:
                        d.pending_offline_reward = {
                            "seconds": int(prev_sec + add_sec),
                            "churu": round(prev_churu + earned, 2),
                        }

    def delete_save_files(self):
        self._save_locked = False
        self.data.save_locked = False
        for path in (self.save_file_path, self.save_file_path + ".bak", self.save_file_path + ".tmp"):
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as e:
                    print(f"파일 삭제 실패 ({path}): {e}")
