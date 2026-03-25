import json
import re
from typing import Dict
from typing import List
from typing import Optional
from file_manager import FileManager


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

            if (len(sub_proto := ndpi_info.get('proto').split('.')) == 2) and sub_proto[0] == 'DNS':
                proto = sub_proto[1]
                if proto in detection_target.get('protocols'):
                    rsp_addr = ndpi_info.get('dns').get('rsp_addr')
                    rsp_type = ndpi_info.get('dns').get('rsp_type')
                    domain = ndpi_info.get('domainame')
                    if rsp_addr and (rsp_type == 1):
                        target_ips = [ip.split(',')[0] for ip in rsp_addr]
                        return {
                            f'{domain}': target_ips
                        }

            if detection_target["domains"]:
                dest_ip = data.get('dest_ip')
                for domain in detection_target["domains"]:
                    ips = list(domain.values())[0]
                    for ip in ips:
                        if ip == dest_ip:
                            name = list(domain.keys())[0]
                            return {
                                'flow_id': data.get('flow_id'),
                                'src_ip': data.get('src_ip'),
                                'dest_ip': dest_ip,
                                'src_port': data.get('src_port'),
                                'dst_port': data.get('dst_port'),
                                'dest_domain': name,
                            }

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
    def read_new_entries(cls, file_path: str, start_position: int) -> tuple[List[Dict], int]:
        entries = []
        new_position = start_position
        detection_target = FileManager.get_target_detection()

        try:
            with open(file_path, 'r') as f:
                f.seek(start_position)

                for line in f:
                    entry = cls.parse_line(detection_target, line)
                    if entry:
                        flow_id = entry.get('flow_id')
                        if flow_id is None:
                            FileManager.add_target_domain(entry)
                            detection_target = FileManager.get_target_detection()
                            continue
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

        return {
            'src_ip': match.group('src_ip'),
            'src_port': int(match.group('src_port')),
            'dest_ip': dest_domain,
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

