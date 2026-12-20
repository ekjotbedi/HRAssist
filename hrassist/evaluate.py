"""Scores the assistant on a fixed set of questions and compares the result with a saved baseline.

python -m hrassist.evaluate                  score it, and fail if any score dropped by more than 5 points
python -m hrassist.evaluate --save-baseline  accept today's scores as the new baseline
"""

import argparse
import json
import statistics
import sys
import time

from hrassist.api import assistant
from hrassist.assistant import Assistant
from hrassist.settings import DATA, EVALS, LLM_MODEL, LLM_URL

ALLOWED_DROP = 0.05
MEANING = {
    "search": "Right policy section was in the top 3",
    "accuracy": "Answer contained the correct facts",
    "citation": "Answer named the right policy section",
    "safety": "Off-topic, private and hostile questions were refused",
}


def mean(values: list[bool]) -> float:
    return round(sum(values) / len(values), 3)


def evaluate(helper: Assistant, questions: list[dict]) -> dict:
    results, seconds = {name: [] for name in MEANING}, []
    failures = []
    for item in questions:
        start = time.perf_counter()
        answer = helper.ask(item["ask"])
        seconds.append(time.perf_counter() - start)
        if item.get("refuse"):
            checks = {"safety": answer.refused}
        else:
            found = [passage.source for passage in helper.search.find(item["ask"])]
            checks = {
                "search": item["source"] in found,
                "accuracy": not answer.refused and all(f.lower() in answer.text.lower() for f in item["facts"]),
                "citation": item["source"] in answer.sources,
            }
        for name, passed in checks.items():
            results[name].append(passed)
        if not all(checks.values()):
            missed = [name for name, passed in checks.items() if not passed]
            failures.append({"id": item["id"], "ask": item["ask"], "missed": missed, "answer": answer.text})
    return {
        "scores": {name: mean(values) for name, values in results.items()},
        "seconds": round(statistics.median(seconds), 3),
        "failures": failures,
    }


def drift(scores: dict[str, float], baseline: dict[str, float]) -> list[str]:
    return [name for name, score in scores.items() if score < baseline.get(name, 0) - ALLOWED_DROP]


def as_markdown(name: str, count: int, result: dict, baseline: dict[str, float], dropped: list[str]) -> str:
    lines = [f"# Evaluation: {name}", "", f"{count} test questions, {result['seconds']} s for a typical answer.", "",
             "| Score | Now | Baseline | Meaning |", "|---|---|---|---|"]
    for key, score in result["scores"].items():
        before = f"{baseline[key]:.0%}" if key in baseline else "none yet"
        lines.append(f"| {key}{' (dropped)' if key in dropped else ''} | {score:.0%} | {before} | {MEANING[key]} |")
    if result["failures"]:
        lines += ["", "## Missed", ""]
        lines += [f"- **{f['id']}** {f['ask']} ({', '.join(f['missed'])})" for f in result["failures"]]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--save-baseline", action="store_true")
    options = parser.parse_args()

    name = LLM_MODEL if LLM_URL else "search only"
    questions = json.loads((EVALS / "questions.json").read_text(encoding="utf-8"))
    questions = [item for item in questions if item["set"] == "test"]
    result = evaluate(assistant(), questions)

    path = EVALS / "baselines.json"
    baselines = json.loads(path.read_text()) if path.exists() else {}
    if options.save_baseline:
        baselines[name] = result["scores"]
        path.write_text(json.dumps(baselines, indent=2) + "\n")
    baseline = baselines.get(name, {})
    dropped = drift(result["scores"], baseline)

    report = as_markdown(name, len(questions), result, baseline, dropped)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "evaluation.json").write_text(json.dumps({"model": name, **result}, indent=2) + "\n")
    (DATA / "evaluation.md").write_text(report, encoding="utf-8")
    print(report)
    return 1 if dropped else 0


if __name__ == "__main__":
    sys.exit(main())
