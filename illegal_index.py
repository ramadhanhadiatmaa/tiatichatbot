import time
import re
import requests
from dataclasses import dataclass
from typing import List, Dict, Tuple
from rapidfuzz import process, fuzz

ILLEGAL_API = "https://ojk-invest-api.vercel.app/api/illegals"

@dataclass
class IllegalEntry:
    id: int
    name: str
    alias: List[str]
    address: List[str]
    web: List[str]
    email: List[str]
    phone: List[str]
    entity_type: str
    activity_type: List[str]
    input_date: str
    description: str

class IllegalIndex:
    """
    Cache & indeks fuzzy disimpan di memori proses Python (in-process).
    - entries: payload terstruktur
    - key2ids/keys: indeks teks untuk fuzzy matching
    - last_loaded + ttl: kontrol refresh otomatis
    """
    def __init__(self, ttl_seconds: int = 86400):
        self.ttl = ttl_seconds
        self.last_loaded: float = 0.0
        self.entries: List[IllegalEntry] = []
        self.keys: List[str] = []
        self.key2ids: Dict[str, List[int]] = {}

    def _normalize(self, s: str) -> str:
        s = s.strip().lower()
        s = re.sub(r"https?://(www\.)?", "", s)
        s = re.sub(r"[^a-z0-9@.\s+-]", " ", s)
        s = re.sub(r"\s+", " ", s)
        return s

    def _extract_domain(self, url: str) -> str:
        u = url.strip().lower()
        u = re.sub(r"^https?://(www\.)?", "", u)
        return u.split("/")[0]

    def load_if_needed(self, force: bool = False) -> None:
        now = time.time()
        need_fetch = force or (now - self.last_loaded > self.ttl) or not self.entries
        if not need_fetch:
            return

        resp = requests.get(ILLEGAL_API, timeout=30)
        resp.raise_for_status()
        raw = resp.json()
        data = raw["data"]["illegals"]

        self.entries = []
        for item in data:
            self.entries.append(
                IllegalEntry(
                    id=item.get("id"),
                    name=item.get("name") or "",
                    alias=item.get("alias") or [],
                    address=item.get("address") or [],
                    web=item.get("web") or [],
                    email=item.get("email") or [],
                    phone=item.get("phone") or [],
                    entity_type=item.get("entity_type") or "",
                    activity_type=item.get("activity_type") or [],
                    input_date=item.get("input_date") or "",
                    description=item.get("description") or "",
                )
            )

        self.key2ids = {}
        for idx, e in enumerate(self.entries):
            candidates = set()
            candidates.add(self._normalize(e.name))
            for a in e.alias:
                candidates.add(self._normalize(a))
            for w in e.web:
                candidates.add(self._normalize(self._extract_domain(w)))
            for em in e.email:
                candidates.add(self._normalize(em))
            for ph in e.phone:
                candidates.add(self._normalize(re.sub(r"[\s-]", "", ph)))

            for c in candidates:
                if not c:
                    continue
                self.key2ids.setdefault(c, []).append(idx)

        self.keys = list(self.key2ids.keys())
        self.last_loaded = now

    def search(self, query: str, limit: int = 5, score_cutoff: int = 80) -> List[Tuple[IllegalEntry, int, str]]:
        """
        Kembalikan list (entry, score, matched_key).
        query bisa berupa: nama, alias, domain, email, nomor HP.
        """
        q = self._normalize(query or "")
        if not q:
            return []

        matches = process.extract(
            q, self.keys, scorer=fuzz.WRatio, limit=limit * 3, score_cutoff=score_cutoff
        )
        results = []
        seen = set()
        for key, score, _ in matches:
            for entry_idx in self.key2ids.get(key, []):
                if entry_idx in seen:
                    continue
                seen.add(entry_idx)
                results.append((self.entries[entry_idx], score, key))
                if len(results) >= limit:
                    break
            if len(results) >= limit:
                break
        return results

ILLEGAL_INDEX = IllegalIndex(ttl_seconds=24 * 3600)
