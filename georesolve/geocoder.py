"""Small, dependency-free address candidate retriever for Sprint 0."""

from __future__ import annotations

import csv
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path


_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_CEP = re.compile(r"\b(\d{5})[- ]?(\d{3})\b")
_NUMBER = re.compile(r"\b\d+[a-z]?\b")
_STREET_PREFIXES = {
    "avenida": "av",
    "av": "av",
    "rua": "r",
    "r": "r",
    "travessa": "tv",
    "trav": "tv",
    "praca": "pc",
    "alameda": "al",
    "estrada": "est",
    "rodovia": "rod",
}


def normalize_text(value: str) -> str:
    """Return a compact, accent-free representation suitable for matching."""
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    tokens = _NON_ALNUM.sub(" ", value.lower()).split()
    if tokens and tokens[0] in _STREET_PREFIXES:
        tokens[0] = _STREET_PREFIXES[tokens[0]]
    return " ".join(tokens)


@dataclass(frozen=True)
class AddressRecord:
    sqlc: str
    longitude: float
    latitude: float
    logradouro: str
    numero: str
    complemento: str
    cep: str
    uso: str
    normalized: str

    def as_result(self, score: float) -> dict[str, object]:
        return {
            "sqlc": self.sqlc,
            "address": f"{self.logradouro}, {self.numero}",
            "complement": self.complemento,
            "cep": self.cep,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "use": self.uso,
            "score": round(score, 4),
        }


class AddressGeocoder:
    """Retrieve likely address records from a manageable CSV sample."""

    def __init__(self, csv_path: str | Path):
        self.csv_path = Path(csv_path)
        if not self.csv_path.exists():
            raise FileNotFoundError(f"Address dataset not found: {self.csv_path}")
        self.records = self._load_records()
        self._token_index = self._build_token_index()

    def _load_records(self) -> list[AddressRecord]:
        records: list[AddressRecord] = []
        with self.csv_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                searchable = normalize_text(
                    " ".join((row["logradouro"], row["numero"], row["cep"]))
                )
                records.append(
                    AddressRecord(
                        sqlc=row["sqlc"],
                        longitude=float(row["longitude"]),
                        latitude=float(row["latitude"]),
                        logradouro=row["logradouro"],
                        numero=row["numero"],
                        complemento=row.get("complemento", ""),
                        cep=row["cep"],
                        uso=row.get("uso", ""),
                        normalized=searchable,
                    )
                )
        if not records:
            raise ValueError(f"Address dataset is empty: {self.csv_path}")
        return records

    def _build_token_index(self) -> dict[str, set[int]]:
        index: dict[str, set[int]] = defaultdict(set)
        for position, record in enumerate(self.records):
            for token in set(record.normalized.split()):
                if len(token) > 1:
                    index[token].add(position)
        return dict(index)

    def _candidate_positions(self, normalized_query: str) -> set[int]:
        tokens = [token for token in normalized_query.split() if len(token) > 1]
        positions: set[int] = set()
        for token in tokens:
            positions.update(self._token_index.get(token, set()))
        return positions or set(range(len(self.records)))

    def search(self, query: str, limit: int = 5) -> list[dict[str, object]]:
        """Return the best lexical candidates for a free-form address query."""
        if not query.strip():
            raise ValueError("Address query cannot be empty")
        if limit < 1:
            raise ValueError("Limit must be at least 1")

        normalized_query = normalize_text(query)
        cep_match = _CEP.search(query)
        query_cep = "".join(cep_match.groups()) if cep_match else ""
        query_numbers = set(_NUMBER.findall(normalized_query))

        scored: list[tuple[float, AddressRecord]] = []
        for position in self._candidate_positions(normalized_query):
            record = self.records[position]
            score = 0.65 * SequenceMatcher(
                None, normalized_query, record.normalized
            ).ratio()
            record_cep = record.cep.replace("-", "")
            if query_cep:
                score += 0.25 if query_cep == record_cep else -0.15
            if record.numero.lower() in query_numbers:
                score += 0.10
            score = max(0.0, min(1.0, score))
            scored.append((score, record))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [record.as_result(score) for score, record in scored[:limit]]
