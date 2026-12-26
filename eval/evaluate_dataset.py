
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agents.rule_engine import decide_action


DATASET = Path("data/raw/sample_conversations.jsonl")


def main():
    records = []

    with DATASET.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    results = []
    correct = 0

    for record in records:
        expected = record["gold"]["action"]

        prediction = decide_action(
            record["customer_turns"],
            record["reason_code"],
        )["action"]

        passed = prediction == expected
        correct += passed

        results.append({
            "conversation_id": record["conversation_id"],
            "reason_code": record["reason_code"],
            "language": record["language"],
            "expected": expected,
            "predicted": prediction,
            "passed": passed,
        })

    total = len(results)
    accuracy = (correct / total * 100) if total else 0

    print("\nDELLIVERY NDR RESCUE — EVALUATION")
    print("=" * 45)
    print(f"Total conversations : {total}")
    print(f"Correct predictions : {correct}")
    print(f"Incorrect           : {total - correct}")
    print(f"Action accuracy     : {accuracy:.2f}%")

    print("\nACCURACY BY LANGUAGE")
    print("-" * 45)

    for language in sorted({r["language"] for r in results}):
        subset = [r for r in results if r["language"] == language]
        passed = sum(r["passed"] for r in subset)
        print(
            f"{language:10} {passed}/{len(subset)} "
            f"({passed / len(subset) * 100:.2f}%)"
        )

    print("\nACCURACY BY EXPECTED ACTION")
    print("-" * 45)

    for action in sorted({r["expected"] for r in results}):
        subset = [r for r in results if r["expected"] == action]
        passed = sum(r["passed"] for r in subset)
        print(
            f"{action:18} {passed}/{len(subset)} "
            f"({passed / len(subset) * 100:.2f}%)"
        )

    failures = [r for r in results if not r["passed"]]

    print(f"\nFAILED CASES: {len(failures)}")
    for result in failures[:30]:
        print(
            f'{result["conversation_id"]} | '
            f'{result["language"]} | '
            f'{result["reason_code"]} | '
            f'expected={result["expected"]} | '
            f'predicted={result["predicted"]}'
        )

    output = Path("eval/results.json")
    output.parent.mkdir(exist_ok=True)

    output.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nDetailed results saved to: {output}")


if __name__ == "__main__":
    main()
