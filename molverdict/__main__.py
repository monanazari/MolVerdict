import argparse
import csv
import json
from pathlib import Path

from .audit import audit
from .dashboard import dashboard
from .distribution import distribution
from .report import render


def main():
    parser = argparse.ArgumentParser(description="Review a UTF-8 LogS CSV")
    parser.add_argument("command", choices=["audit"])
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--key")
    parser.add_argument("--target")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--out", type=Path, default=Path("reports/audit"))
    args = parser.parse_args()
    try:
        result = audit(
            args.csv_file, key=args.key, target=args.target, threshold=args.threshold
        )
        outputs = {
            "audit.json": json.dumps(result, indent=2, allow_nan=False),
            "index.html": render(result),
        }
        if result["statistics"]["points"]:
            outputs["atlas.html"] = distribution(result)
            outputs["dashboard.html"] = dashboard(args.csv_file.read_bytes())
        args.out.mkdir(parents=True, exist_ok=True)
        if any((args.out / name).exists() for name in outputs):
            parser.error("Report exists. Choose a new --out directory.")
        for name, content in outputs.items():
            with (args.out / name).open("x", encoding="utf-8") as file:
                file.write(content)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(
        f"{result['records']} records; {len(result['findings'])} events. See {args.out}"
    )


if __name__ == "__main__":
    main()
