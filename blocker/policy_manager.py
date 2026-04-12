import yaml
from typing import Dict
from typing import Any
from config import Config


class PolicyManager:
    def __init__(self):
        self.config_path = Config.blocker_policy
        self._load_config()

    def _load_config(self):
        with open(self.config_path, 'r') as f:
            self._config = yaml.safe_load(f)

        self._default = self._config.get('default', {})
        self._protocols = self._config.get('protocols', {})

    def get_rule(self, protocol: str) -> Dict[str, Any]:
        rule = self._protocols.get(protocol, {}).copy()
        merged = self._default.copy()
        merged.update(rule)
        return merged

    def reload(self):
        self._load_config()
