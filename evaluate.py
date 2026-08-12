"""Reproducible lexical retrieval benchmark for GeoResolve Sprint 0."""

from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

from georesolve import AddressGeocoder


def remove_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def typo(text: str) -> str:
    words = text.split()
    eligible = [i for i, word in enumerate(words) if len(word) >= 6]
    if not eligible:
        return text
    index = eligible[0]
    word = words[index]
    middle = max(1, len(word) // 2 - 1)
    words[index] = word[:middle] + word[middle + 1] + word[middle] + word[middle + 2 :]
    return " ".join(words)


def variants(row: dict[str, str]) -> dict[str, str]:
    street = row["logradouro"]
    number = row["numero"]
    cep = row["cep"]
    full = f"{street}, {number}, {cep}"
    return {
        "original": full,
        "sem_acentos": remove_accents(full),
        "sem_cep": f"{street}, {number}",
        "ordem_invertida": f"{number}, {street}, {cep}",
        "erro_digitacao": typo(full),
    }


def load_sample(path: Path, count: int, seed: int) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if count > len(rows):
        raise ValueError(f"Requested {count} rows, but dataset has only {len(rows)}")
    return random.Random(seed).sample(rows, count)


def evaluate(dataset: Path, count: int, seed: int, output_dir: Path) -> dict:
    geocoder = AddressGeocoder(dataset)
    rows = load_sample(dataset, count, seed)
    details: list[dict[str, object]] = []

    for row in rows:
        expected = row["sqlc"]
        for degradation, query in variants(row).items():
            started = time.perf_counter()
            candidates = geocoder.search(query, limit=5)
            elapsed_ms = (time.perf_counter() - started) * 1000
            ids = [candidate["sqlc"] for candidate in candidates]
            details.append(
                {
                    "expected_sqlc": expected,
                    "degradation": degradation,
                    "query": query,
                    "top1_sqlc": ids[0] if ids else "",
                    "top1_correct": bool(ids and ids[0] == expected),
                    "top5_correct": expected in ids,
                    "elapsed_ms": round(elapsed_ms, 3),
                }
            )

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for detail in details:
        grouped[str(detail["degradation"])].append(detail)

    def aggregate(items: list[dict[str, object]]) -> dict[str, float | int]:
        return {
            "queries": len(items),
            "top1_accuracy": round(sum(bool(x["top1_correct"]) for x in items) / len(items), 4),
            "top5_accuracy": round(sum(bool(x["top5_correct"]) for x in items) / len(items), 4),
            "mean_ms": round(statistics.mean(float(x["elapsed_ms"]) for x in items), 3),
            "median_ms": round(statistics.median(float(x["elapsed_ms"]) for x in items), 3),
        }

    report = {
        "dataset": str(dataset),
        "seed": seed,
        "addresses": count,
        "variants_per_address": len(variants(rows[0])),
        "overall": aggregate(details),
        "by_degradation": {name: aggregate(items) for name, items in grouped.items()},
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "evaluation.json").open("w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    with (output_dir / "evaluation_details.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=details[0].keys())
        writer.writeheader()
        writer.writerows(details)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path("data/address_sample.csv"))
    parser.add_argument("--addresses", type=int, default=200)
    parser.add_argument("--seed", type=int, default=5978)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    report = evaluate(args.dataset, args.addresses, args.seed, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

