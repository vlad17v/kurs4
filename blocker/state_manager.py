import json
import os
import yaml
from typing import Dict
from typing import Any
from config import Config


class FileManager:
    def __init__(self):
        self.state_file = Config.state_file
        self.state = self._load_state()

    def _load_state(self) -> Dict[str, Any]:
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_state(self):
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)

    def get_file_position(self, file_path: str) -> int:
        return self.state.get(file_path, {}).get('position', 0)

    def set_file_position(self, file_path: str, position: int):
        if file_path not in self.state:
            self.state[file_path] = {}
        self.state[file_path]['position'] = position

    def get_processed_flows(self) -> set:
        return set(self.state.get('processed_flows', []))

    def add_processed_flow(self, flow_id: int):
        if 'processed_flows' not in self.state:
            self.state['processed_flows'] = []
        self.state['processed_flows'].append(flow_id)
        if len(self.state['processed_flows']) > 10000:
            self.state['processed_flows'] = self.state['processed_flows'][-10000:]

    @staticmethod
    def add_target_domain(domain: dict):
        target_detection = FileManager.get_target_detection()
        domains = target_detection.get('domains')
        for target_domain in domains:
            if list(domain.keys())[0] in target_domain:
                return

        target_detection['domains'].append(domain)

        with open(Config.detection_target, 'w') as f:
            json.dump(target_detection, f, indent=2)

    @staticmethod
    def get_target_detection() -> dict:
        target_detection = {}
        with open(Config.detection_target, 'r') as f:
            target_detection = json.load(f)

        return target_detection

