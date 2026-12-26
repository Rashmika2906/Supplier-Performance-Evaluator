"""Run the before/after prompt experiment.

From the project root (with GROQ_API_KEY in .env):
    python scripts/run_prompt_ab.py              # all 5 templates, 3 runs each version
    python scripts/run_prompt_ab.py --runs 2 --only 01,03
Writes prompts/templates/results.md and results.json.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import prompt_lab  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(prompt_lab.main())
