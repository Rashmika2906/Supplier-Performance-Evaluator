# prompts/: all prompts in this project

| Where | What |
|-------|------|
| `review_note.txt`, `improvement_email.txt`, `base_summary.txt` | the 3 prompts the app uses (identical to the v2 templates 01-03) |
| `templates/` | all **5 prompt templates**, each with a before (v1) and after (v2) file, plus the scoring method and generated `results.md` |
| `CHANGELOG.md` | the mini-project's ONE prompt change, with how it was re-tested |

A test (`tests/test_prompt_lab.py`) fails if the app's prompt files ever drift from the v2 templates.
