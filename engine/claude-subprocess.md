# Engine: Claude as a Subprocess

> Use the Claude CLI from Python for batch narrative generation — the pattern behind `starters/weekly-digest/`.

## Why subprocess, not the API SDK

- **No API key management** for solo/local use — leverage your Claude Code session
- **Reads files directly** without you marshaling JSON over the wire
- **Honors your local CLAUDE.md** and `analytics-os/definitions/` automatically
- **Streamlined for one-shot prompts** — request → markdown → done

The API SDK is better for: production servers, parallel batch jobs at scale, and apps you ship.

## The pattern

```python
import subprocess
from pathlib import Path

def claude_narrate(prompt_template: Path, context_files: list[Path], data_table: str) -> str:
    """
    Invoke Claude CLI with a templated prompt + context files + a data table.
    Returns the narrative as a markdown string.
    """
    full_prompt = prompt_template.read_text()
    for f in context_files:
        full_prompt += f"\n\n## Context: {f.name}\n\n{f.read_text()}"
    full_prompt += f"\n\n## Data to narrate\n\n{data_table}"

    result = subprocess.run(
        ["claude", "-p", full_prompt],  # -p for one-shot prompt mode
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Claude CLI failed: {result.stderr}")
    return result.stdout
```

## Anti-patterns

- **Don't shell out in a hot loop.** Each invocation has startup cost. Batch your needs.
- **Don't pipe raw stdout into another tool** without parsing. Claude output is markdown — treat it as text.
- **Don't trust numerical claims in generated prose.** Always cross-check against the source table — see `prompts/report-narrative.md` for the guardrail.

## Voice control

To keep generated prose in *your* voice rather than corporate defaults:
- Include a `voice` section in `analytics-os/CLAUDE.md` with style rules
- Ban specific phrases ("leverage", "drive", "ladder up") in the prompt
- Provide 2-3 example sentences of acceptable voice

## Slash commands

For repeatable invocations, define a `.claude/commands/weekly-digest.md` slash command that the user runs interactively. See `starters/weekly-digest/` (Phase 3) for the worked pattern.
