import json
from config import Config


class DetectionTargetManager:
    @staticmethod
    def add_target_domain(domain: dict):
        target_detection = DetectionTargetManager.get_target_detection()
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
