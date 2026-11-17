# save_manager.py
import json
import os
import shutil
import time
import base64
from config import (
    XOR_SECRET_KEY,
    MAX_CHURU,
    MAX_LEAVE_TICKETS,
    INITIAL_LEAVE_TICKETS,
)


class SaveManager:
    def __init__(self, data):
        self.data = data
        self.save_file_path = os.path.join(data.base_path, "save_data.json")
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

    def save_game(self, force_sync=False):
        if self._save_locked:
            return

        d = self.data
        save_dict = {
            "churu": d.churu,
            "rebirth_tier": d.rebirth_tier,
            "is_cursed": d.is_cursed,
            "cat_name": d.cat_name,
            "cat_style": d.cat_style,
            "unlocked_styles": d.unlocked_styles,
            "unlocked_achievements": list(d.unlocked_achievements),
            "unseen_achievements": d.unseen_achievements,
            "stats": d.stats,
            "cats_count": {k: v["count"] for k, v in d.cats.items()},
            "upgrades_level": {k: v["level"] for k, v in d.upgrades.items()},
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

    def load_game(self):
        self._save_locked = False
        bak_file = self.save_file_path + ".bak"

        if self._try_load_file(self.save_file_path):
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
        d = self.data
        d.cat_name = save_dict.get("cat_name", "밤티냥이")
        if isinstance(save_dict.get("cat_style"), dict):
            d.cat_style.update(save_dict["cat_style"])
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

        d.churu = min(float(MAX_CHURU), float(save_dict.get("churu", 0.0)))
        d.rebirth_tier = save_dict.get("rebirth_tier", 0)
        d.is_cursed = bool(save_dict.get("is_cursed", False))

        if d.stats["rebirth_count"] < d.rebirth_tier:
            d.stats["rebirth_count"] = d.rebirth_tier
        if d.stats["total_churu"] < d.churu:
            d.stats["total_churu"] = d.churu

        cats_data = save_dict.get("cats_count") or save_dict.get("cats") or {}
        for key, count in cats_data.items():
            if key in d.cats:
                d.cats[key]["count"] = count

        upgs_data = save_dict.get(
            "upgrades_level") or save_dict.get("upgrades") or {}
        for key, level in upgs_data.items():
            if key in d.upgrades:
                d.upgrades[key]["level"] = level

        d.sync_static_stats()
        d.evaluate_achievements()
        d.calculate_costs_and_stats()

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
                MAX_OFFLINE_SEC = 8 * 3600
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
        for path in (self.save_file_path, self.save_file_path + ".bak", self.save_file_path + ".tmp"):
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as e:
                    print(f"파일 삭제 실패 ({path}): {e}")
