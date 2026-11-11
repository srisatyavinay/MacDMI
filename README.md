# MacDMI

A macOS port of the Declarative Model Interface (DMI) for LLM computer-use agents
(Wang, Li, Chen, *From Imperative to Declarative: Towards LLM-friendly OS Interfaces for
Boosted Computer-Use Agents*, EuroSys '26), built on macOS Accessibility (`AXUIElement`)
instead of Windows UI Automation.

Differences from the Windows implementation are tracked in
[docs/OS_DIFFERENCES.md](docs/OS_DIFFERENCES.md).

## Setup

Requires macOS and Python 3.14.

```bash
python3.14 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env   # then fill in API keys
```

The process running MacDMI (your terminal app) needs **Accessibility** and
**Screen Recording** permission in System Settings → Privacy & Security.
