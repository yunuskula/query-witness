import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from .corpus import CASES
from .engines import CACHE, prepare
from .runner import run, save


def main(argv=None):
    parser = argparse.ArgumentParser(description="Replay SQLite wrong-result regressions.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list cases and upstream reports")
    show = commands.add_parser("show", help="print an executable SQL fixture")
    show.add_argument("case", choices=CASES)
    show.add_argument("sample")
    show.add_argument("--control", action="store_true")
    show.add_argument("--plan", action="store_true", help="explain the final SELECT")

    verify = commands.add_parser("verify", help="verify pinned historical and reference results")
    verify.add_argument("--cache", type=Path, default=CACHE)
    verify.add_argument("--offline", action="store_true", help="use existing source archives")
    check = commands.add_parser("check", help="check a local SQLite shell against the expected results")
    check.add_argument("binary", type=Path)
    for command in (verify, check):
        command.add_argument("--case", choices=CASES, action="append", dest="cases")
        command.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    if args.command == "list":
        for case in CASES.values():
            print(f"{case.key:19} {case.affected:8} {', '.join(case.datasets):24} {case.source}")
        return 0
    if args.command == "show":
        case = CASES[args.case]
        if args.sample not in case.datasets:
            parser.error(f"Available datasets: {', '.join(case.datasets)}")
        print(case.script(args.sample, "control" if args.control else "query", args.plan), end="")
        return 0
    cases = [CASES[name] for name in dict.fromkeys(args.cases or CASES)]
    try:
        if args.command == "check":
            report = run(cases, None, args.binary.resolve())
        else:
            report = run(cases, lambda v: prepare(v, args.cache, args.offline))
        if args.report:
            save(report, args.report)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as err:
        print(f"Execution error: {err}", file=sys.stderr)
        return 2
    failed = 0
    for row in report["runs"]:
        print(f"{row['engine']:10} {row['case']:18} {row['sample']:16} {row['outcome']}")
        if row["outcome"] not in {"reproduced", "matched"}:
            failed += 1
            print("  " + json.dumps({k: row[k] for k in ("control", "observed", "required")}))
    print(f"{len(report['runs'])} runs, {failed} unexpected.")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
