"""Run the required chain and retain real tool output and exit codes."""

import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "latest"


def run(name, arguments, diagnostic=False):
    command = [sys.executable, "-m", *arguments]
    result = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        env=dict(os.environ, PYTHONIOENCODING="utf-8", NO_COLOR="1"),
    )
    (OUT / f"{name}.txt").write_text(result.stdout, encoding="utf-8")
    print(f"{name}: exit {result.returncode}", flush=True)
    print(result.stdout, flush=True)
    return {
        "name": name,
        "command": shlex.join(["python", "-m", *arguments]),
        "exit_code": result.returncode,
        "diagnostic": diagnostic,
        "output": result.stdout,
    }


def save(results):
    metadata = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "commit": os.getenv("GITHUB_SHA", "local working tree"),
        "run_url": (
            f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/"
            f"{os.environ['GITHUB_RUN_ID']}"
            if os.getenv("GITHUB_RUN_ID")
            else "local"
        ),
    }
    lines = [
        "# Фактический отчёт",
        "",
        *[f"- {key}: {value}" for key, value in metadata.items()],
        "",
        "| Проверка | Код возврата | Режим |",
        "|---|---:|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['name']} | {r['exit_code']} | {'диагностика tests' if r['diagnostic'] else 'обязательная'} |"
        )
    for r in results:
        lines.extend(
            [
                "",
                f"## {r['name']}",
                "",
                f"Команда: `{r['command']}`",
                "",
                f"Код возврата: {r['exit_code']}",
                "",
                "````text",
                r["output"],
                "````",
            ]
        )
    lines += [
        "",
        "Диагностика tests сохраняет исходные коды возврата; её находки разобраны в reports/analysis.md.",
        "Все обязательные проверки останавливают цепочку при ненулевом коде.",
    ]
    report = "\n".join(lines) + "\n"
    (OUT / "report.md").write_text(report, encoding="utf-8")
    (OUT / "status.json").write_text(
        json.dumps(
            {
                "metadata": metadata,
                "checks": [
                    {k: v for k, v in r.items() if k != "output"} for r in results
                ],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(report)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    commands = [
        ("black", ["black", "--check", "--diff", "--workers", "1", "."]),
        ("flake8", ["flake8", "src", "--extend-ignore=CCR001"]),
        (
            "complexity",
            ["flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
        ),
        ("pyrefly", ["pyrefly", "check", "--python-interpreter-path", sys.executable]),
        ("vulture", ["vulture", "src", "vulture_whitelist.py"]),
        ("bandit", ["bandit", "-r", "src"]),
        ("pytest", ["pytest", "-q"]),
    ]
    results = []
    try:
        for name, args in commands:
            result = run(name, args)
            results.append(result)
            if result["exit_code"]:
                return result["exit_code"]
        for name, args, allowed in [
            ("vulture-tests", ["vulture", "tests"], {0, 3}),
            ("bandit-tests", ["bandit", "-r", "tests"], {0, 1}),
        ]:
            result = run(name, args, diagnostic=True)
            results.append(result)
            if result["exit_code"] not in allowed:
                return result["exit_code"]
        return 0
    finally:
        save(results)


if __name__ == "__main__":
    sys.exit(main())
