from dataclasses import dataclass
from typing import Optional
from typing import Dict
from typing import List


@dataclass
class MatchResult:
    ndpi_entry: Dict
    marzban_entry: Dict
    username: str
    email: str
    matched: bool

    @property
    def description(self) -> str:
        if self.matched:
            return (f"Найдено соответствие: {self.ndpi_entry['src_ip']}:{self.ndpi_entry['src_port']} -> "
                    f"{self.ndpi_entry['dest_ip']}:{self.ndpi_entry['dst_port']} | "
                    f"Пользователь: {self.username} ({self.email})")
        return "Совпадение не найдено"


class FlowMatcher:

    def __init__(self):
        self.marzban_entries_cache = {}

    def add_marzban_entries(self, entries: List[Dict]):
        for entry in entries:
            key = f"{entry['dest_ip']}:{entry['dest_port']}"
            self.marzban_entries_cache[key] = entry

    def find_match(self, ndpi_entry: Dict) -> Optional[MatchResult]:
        dest_domain = ndpi_entry.get('dest_domain')

        if dest_domain:
            dest_key = f"{dest_domain}:{ndpi_entry['dst_port']}"
        else:
            dest_key = f"{ndpi_entry['dest_ip']}:{ndpi_entry['dst_port']}"

        if dest_key in self.marzban_entries_cache:
            marzban_entry = self.marzban_entries_cache[dest_key]

            email = marzban_entry['email']
            username = email.split('.')[1] if '.' in email else email

            return MatchResult(
                ndpi_entry=ndpi_entry,
                marzban_entry=marzban_entry,
                username=username,
                email=email,
                matched=True
            )

        return None

    def clear_cache(self):
        self.marzban_entries_cache.clear()

