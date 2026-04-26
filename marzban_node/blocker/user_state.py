import csv
import json
import os
import time
import logging
from typing import List
from typing import Dict
from config import Config


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.blocker_logs),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class UserStateManager:
    def __init__(self):
        self.active_path = Config.blocked_users_file
        self.history_path = Config.blocked_history
        self._ensure_files()

    def _ensure_files(self):
        for path in (self.active_path, self.history_path):
            dirname = os.path.dirname(path)
            if dirname:
                os.makedirs(dirname, exist_ok=True)
            if not os.path.exists(path):
                with open(path, 'w') as f:
                    if path == self.active_path:
                        f.write("username;protocol;action;applied_at;params\n")
                logger.info(f"Создан файл : {path}")

    def get_active_blocks(self) -> List[Dict]:
        blocks = []
        if not os.path.exists(self.active_path):
            return blocks
        with open(self.active_path, 'r') as f:
            reader = csv.DictReader(f, delimiter=';')
            for row in reader:
                row['applied_at'] = int(row['applied_at'])
                row['params'] = json.loads(row['params'])
                blocks.append(row)
        return blocks

    def is_user_blocked(self, username: str, protocol: str) -> bool:
        blocks = self.get_active_blocks()
        return any((b['username'] == username) and (b['protocol'] == protocol) for b in blocks)

    def add_block(self, username: str, protocol: str, action: str, params: dict):
        applied_at = int(time.time())
        params_str = json.dumps(params)
        line = f"{username};{protocol};{action};{applied_at};{params_str}\n"
        with open(self.active_path, 'a', encoding='utf-8') as f:
            f.write(line)

    def log_history(self, username: str, protocol: str, action: str, params: dict = None):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"{timestamp} - {username} - {protocol} - {action}"
        if params:
            line += f" - {json.dumps(params)}"

        with open(self.history_path, 'a') as f:
            f.write(line + "\n")
