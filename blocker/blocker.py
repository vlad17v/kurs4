import time
import logging
from datetime import datetime
from typing import List
from typing import Dict
from config import Config
from state_manager import StateManager
from log_parser import NDPILogParser
from log_parser import MarzbanLogParser
from marzban_api import MarzbanAPI
from matcher import FlowMatcher
from user_state import UserStateManager
from policy_manager import PolicyManager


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
        self.state_manager = StateManager()
        self.user_state_manager = UserStateManager()
        self.policy_manager = PolicyManager()
        self.marzban_api = MarzbanAPI(
            Config.marzban_api_url,
            Config.marzban_admin_username,
            Config.marzban_admin_password
        )
        self.flow_matcher = FlowMatcher()

        self.blocked_users_file = Config.blocked_users_file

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
                protocol = entry.get('proto', 'unknown')
                self._handle_violation(match.username, protocol)

            if flow_id:
                self.state_manager.add_processed_flow(flow_id)

        self.state_manager.save_state()

    def _read_ndpi_logs(self) -> List[Dict]:
        ndpi_log_path = self.get_current_ndpi_log()
        position = self.state_manager.get_file_position(ndpi_log_path)

        entries, new_position = NDPILogParser.read_new_entries(
            ndpi_log_path, position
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

    def _handle_violation(self, username: str, protocol: str):
        if self.user_state_manager.is_user_blocked(username, protocol):
            return

        rule = self.policy_manager.get_rule(protocol)
        action = rule.get('action')
        params = {}

        success = False
        if action == 'revoke':
            success = self.marzban_api.revoke_user_subscription(username)
        elif action == 'suspend':
            duration = rule.get('expire', 0)
            if duration > 0:
                success = self.marzban_api.suspend_user(username, duration)
                if success:
                    params['duration'] = duration
        elif action == 'disable':
            success = self.marzban_api.disable_user(username)
        elif action == 'throttle':
            data_limit = rule.get('data_limit', 0)
            if data_limit > 0:
                success = self.marzban_api.throttle_user(username, data_limit)
                if success:
                    params['data_limit'] = data_limit
        else:
            logger.error(f"Неизвестное действие {action} для протокола {protocol}")
            return

        if success:
            self.user_state_manager.add_block(username, protocol, action, params)
            self.user_state_manager.log_history(username, protocol, action, params)
            logger.warning(f"Применено действие {action} к пользователю {username} за протокол {protocol}")
        else:
            logger.error(f"Не удалось применить действие {action} к {username} за {protocol}")

