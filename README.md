# Local Answer Evaluator

A small Python CLI for scoring AI assistant answers against reference answers using deterministic local rules. It does not call external LLM APIs.

## Usage

Run the evaluator with any JSON file path:

```bash
python3 evaluate.py sample_input.json
```

Every successful run writes the result to `evaluation_output.json` in the current folder and also prints the same JSON to stdout.

You can choose a different output file:

```bash
python3 evaluate.py sample_input.json --output results.json
```

The input file must contain a JSON list of evaluation items:

```json
[
  {
    "id": "1",
    "prompt": "What is 2 + 2?",
    "reference_answer": "4",
    "model_answer": "The answer is 4."
  }
]
```

## Scoring

- Answers are normalized by lowercasing and trimming whitespace.
- Exact normalized matches receive `1.0`.
- Missing or empty reference/model answers receive `0.0`.
- Otherwise, the score is based on token overlap:

```text
shared unique reference tokens / total unique reference tokens
```

Token-overlap scores of `1.0` count as exact matches in the summary.

## Output

The CLI writes JSON to the output file and prints JSON to stdout:

```json
{
  "items": [
    {
      "id": "1",
      "score": 1.0,
      "reason": "All reference tokens appear in the model answer."
    }
  ],
  "summary": {
    "average_score": 1.0,
    "number_of_items": 1,
    "number_of_exact_matches": 1,
    "number_of_failed_items": 0
  }
}
```

## Next Improvements

- Make each `reason` clearer by showing the overlapping tokens used to calculate the score.
- For `0.0` scores, explain whether the failure came from missing answers, no comparable tokens, or no overlap with the reference answer.
- Consider adding optional debug fields such as `reference_tokens`, `model_tokens`, and `overlapping_tokens` for easier troubleshooting.
