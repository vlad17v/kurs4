import json
import re
import socket
from typing import Dict
from typing import List
from typing import Optional


LOG_PATTERN = re.compile(
        r'(?P<date>\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})\s+'
        r'from\s+(?P<src_ip>\S+):(?P<src_port>\d+)\s+'
        r'accepted\s+(?P<protocol>\S+):'
        r'(?P<dest_domain>\S+):(?P<dest_port>\d+)\s+'
        r'\[.*?\]\s+email:\s+(?P<email>.+)'
    )


class NDPILogParser:

    @staticmethod
    def parse_line(detection_target: dict, line: str) -> Optional[Dict]:
        try:
            data = json.loads(line.strip())
            if not isinstance(data, dict):
                return None

            ndpi_info = data.get('ndpi', {})
            if (ndpi_info.get('proto') not in detection_target.get('protocols')
                    and ndpi_info.get('category') not in detection_target.get('categories')
                    and ndpi_info.get('proto_by_ip') not in detection_target.get('protocols')):
                return None

            return {
                'flow_id': data.get('flow_id'),
                'src_ip': data.get('src_ip'),
                'dest_ip': data.get('dest_ip'),
                'src_port': data.get('src_port'),
                'dst_port': data.get('dst_port')
            }
        except json.JSONDecodeError:
            return None

    @classmethod
    def read_new_entries(cls, detection_target: dict, file_path: str, start_position: int) -> tuple[List[Dict], int]:
        entries = []
        new_position = start_position

        try:
            with open(file_path, 'r') as f:
                f.seek(start_position)

                for line in f:
                    entry = cls.parse_line(detection_target, line)
                    if entry:
                        entries.append(entry)

                new_position = f.tell()
        except FileNotFoundError:
            pass

        return entries, new_position


class MarzbanLogParser:

    @classmethod
    def parse_line(cls, line: str) -> Optional[Dict]:
        match = LOG_PATTERN.match(line.strip())
        if not match:
            return None

        dest_domain = match.group('dest_domain')

        try:
            dest_ip = socket.gethostbyname(dest_domain)
        except Exception:
            dest_ip = ""

        return {
            'src_ip': match.group('src_ip'),
            'src_port': int(match.group('src_port')),
            'dest_ip': dest_ip,
            'dest_port': int(match.group('dest_port')),
            'email': match.group('email').strip()
        }

    @classmethod
    def read_new_entries(cls, file_path: str, start_position: int) -> tuple[List[Dict], int]:
        entries = []
        new_position = start_position

        try:
            with open(file_path, 'r') as f:
                f.seek(start_position)

                for line in f:
                    entry = cls.parse_line(line)
                    if entry:
                        entries.append(entry)

                new_position = f.tell()
        except FileNotFoundError:
            pass

        return entries, new_position

