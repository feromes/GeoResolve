"""Create a deterministic, deduplicated sample from the full IPTU CSV."""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path


def prepare_sample(source: Path, destination: Path, size: int, seed: int) -> int:
    randomizer = random.Random(seed)
    reservoir: list[dict[str, str]] = []
    seen_addresses: set[tuple[str, str, str]] = set()
    unique_count = 0

    with source.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames
        if not fieldnames:
            raise ValueError("Source CSV has no header")

        for row in reader:
            key = (row["logradouro"], row["numero"], row["cep"])
            if key in seen_addresses:
                continue
            seen_addresses.add(key)
            unique_count += 1
            if len(reservoir) < size:
                reservoir.append(row)
            else:
                index = randomizer.randrange(unique_count)
                if index < size:
                    reservoir[index] = row

    destination.parent.mkdir(parents=True, exist_ok=True)
    reservoir.sort(key=lambda row: row["sqlc"])
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(reservoir)
    return len(reservoir)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--size", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=5978)
    args = parser.parse_args()
    count = prepare_sample(args.source, args.destination, args.size, args.seed)
    print(f"Wrote {count} unique addresses to {args.destination}")


if __name__ == "__main__":
    main()

