# ai-chat-export-to-obsidian-cli-lite

Zero-dependency Python 3 CLI that converts official **ChatGPT** (`conversations.json` with `mapping` tree branching) and **Claude** (`conversations.json` with `chat_messages` arrays) exports into clean **Obsidian / Notion Markdown notes** — 100% offline, with zero network calls.

## Features

- Follows the active `current_node` branch in ChatGPT exports (ignores system prompts and abandoned draft branches).
- Reads both `text` and structured `content` text blocks in Claude exports.
- Writes date-organized Markdown files (`YYYY-MM/YYYY-MM-DD-slug.md`) with YAML frontmatter and keyword tags (`ai/coding`, `ai/research`, `ai/writing`, `ai/data`, `ai/product`, `ai/email`, `ai/planning`).
- Generates a searchable `INDEX.md` sorted newest-first.
- Includes `--dry-run`, `--min-messages`, `--tag-prefix`, and `--format auto|chatgpt|claude`.

## Usage

Requires Python 3.10+ (standard library only, no `pip install`).

```bash
# Preview export without writing files
python3 chat_export_to_vault.py --input fixtures/sample_chatgpt_export.json --output ./my-vault --dry-run

# Convert ChatGPT or Claude conversations.json into Markdown + INDEX.md
python3 chat_export_to_vault.py --input path/to/conversations.json --output ./my-vault --min-messages 2
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## Companion Full Vault (Optional)

This CLI is open-sourced (MIT) from the **AI Chat & Research Workflow Vault (2026)**:

| Component | This MIT Repo | Full 2026 Vault ($18.75 launch) |
| --- | :---: | :---: |
| Offline ChatGPT/Claude → Markdown CLI + tests | Included | Included |
| Structured ChatGPT/Claude/Gemini workflows | — | **180 workflows (9 tracks)** |
| Offline searchable HTML workbench + live `{{variable}}` editor | — | **Included** |
| Notion / Airtable CSV + JSON import files | — | **Included** |
| Personal & team commercial license | MIT CLI | **Full catalog license** |

**[Preview 3 live workflows ($25 → $18.75 with `WELCOME25`)](https://windseed.app/ai-workflow-vault)**

No account required · Instant Dodo Payments ZIP download · 14-day refund guarantee.
