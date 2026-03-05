import time
import os
import json
import logging
from datetime import datetime
from typing import List
from typing import Dict
from config import Config
from state_file_manager import StateFileManager
from log_parser import NDPILogParser
from log_parser import MarzbanLogParser
from marzban_api import MarzbanAPI
from matcher import FlowMatcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.blocker_logs),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class Blocker:
    def __init__(self):
        self.state_manager = StateFileManager(Config.state_file)
        self.marzban_api = MarzbanAPI(
            Config.marzban_api_url,
            Config.marzban_admin_username,
            Config.marzban_admin_password
        )
        self.flow_matcher = FlowMatcher()

        self.blocked_users_file = Config.blocked_users_file

        self._ensure_blocked_file_exists()
        self.detection_target = Blocker.read_detection_target()

    @staticmethod
    def read_detection_target():
        data = {}
        with open(Config.detection_target, 'r') as f:
            data = json.load(f)

        return data

    def _ensure_blocked_file_exists(self):
        try:
            os.makedirs(os.path.dirname(self.blocked_users_file), exist_ok=True)

            if not os.path.exists(self.blocked_users_file):
                with open(self.blocked_users_file, 'w') as f:
                    f.write("# Файл заблокированных пользователей\n")
                    f.write("# Каждая строка - имя пользователя (username)\n")
                    f.write("# Удалите строку чтобы разрешить повторную блокировку\n\n")
                logger.info(f"Создан файл заблокированных пользователей: {self.blocked_users_file}")
        except Exception as e:
            logger.error(f"Ошибка создания файла заблокированных пользователей: {e}")

    def _is_user_blocked(self, username: str) -> bool:
        try:
            if not os.path.exists(self.blocked_users_file):
                return False

            with open(self.blocked_users_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    if line == username:
                        return True
            return False
        except Exception as e:
            logger.error(f"Ошибка чтения файла заблокированных: {e}")
            return False

    def _add_user_to_blocked_file(self, username: str):
        try:
            if self._is_user_blocked(username):
                logger.info(f"Пользователь {username} уже есть в файле заблокированных")
                return

            with open(self.blocked_users_file, 'a') as f:
                f.write(f"{username}\n")
            logger.info(f"Пользователь {username} добавлен в файл заблокированных")

            self._log_blocked_user(username)

        except Exception as e:
            logger.error(f"Ошибка записи в файл заблокированных: {e}")

    def _log_blocked_user(self, username: str):
        try:
            with open(Config.blocked_history, 'a') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"{timestamp} - {username}\n")
        except:
            pass

    def get_current_ndpi_log(self) -> str:
        today = datetime.now().strftime('%Y%m%d')
        return f"{Config.ndpi_log_dir}/ndpi_{today}.json"

    def process(self):
        logger.info("Запуск Blocker...")

        while True:
            try:
                self._process_iteration()
                time.sleep(int(Config.check_interval))
            except KeyboardInterrupt:
                logger.info("Остановка по запросу пользователя")
                break
            except Exception as e:
                logger.error(f"Ошибка в основном цикле: {e}")
                time.sleep(int(Config.check_interval))

    def _process_iteration(self):
        ndpi_entries = self._read_ndpi_logs()
        marzban_entries = self._read_marzban_logs()

        if not ndpi_entries:
            return

        self.flow_matcher.add_marzban_entries(marzban_entries)

        processed_flows = self.state_manager.get_processed_flows()

        for entry in ndpi_entries:
            flow_id = entry.get('flow_id')

            if flow_id in processed_flows:
                continue

            match = self.flow_matcher.find_match(entry)

            if match and match.matched:
                self._handle_protocols_detection(match)

            if flow_id:
                self.state_manager.add_processed_flow(flow_id)

        self.state_manager.save_state()

    def _read_ndpi_logs(self) -> List[Dict]:
        ndpi_log_path = self.get_current_ndpi_log()
        position = self.state_manager.get_file_position(ndpi_log_path)

        entries, new_position = NDPILogParser.read_new_entries(
            self.detection_target, ndpi_log_path, position
        )

        if entries:
            self.state_manager.set_file_position(ndpi_log_path, new_position)

        return entries

    def _read_marzban_logs(self) -> List[Dict]:
        position = self.state_manager.get_file_position(Config.marzban_log_path)

        entries, new_position = MarzbanLogParser.read_new_entries(
            Config.marzban_log_path, position
        )

        if entries:
            self.state_manager.set_file_position(Config.marzban_log_path, new_position)

        return entries

    def _handle_protocols_detection(self, match):
        username = match.username

        try:
            if self._is_user_blocked(username):
                return

            logger.warning(f"Обнаружен протокол: {match.description}")

            success = self.marzban_api.revoke_user_subscription(username)

            if success:
                logger.warning(f"Подписка пользователя {username} отозвана")
                self._add_user_to_blocked_file(username)
            else:
                logger.error(f"Не удалось отозвать подписку для {username}")

        except Exception as e:
            logger.error(f"Ошибка при обработке пользователя {username}: {e}")

