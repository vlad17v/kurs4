import json
import os
from typing import Dict
from typing import Any
from config import Config


class StateFileManager:
    def __init__(self):
        self.state_file = Config.state_file
        self.state = self._load_state()
        self.save_state()

    def _load_state(self) -> Dict[str, Any]:
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {"target_ips": []}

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
    def add_target_ip(ip: str):
