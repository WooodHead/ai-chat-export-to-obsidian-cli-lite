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

## Live Companion Tools

- **Search & filter AI chat history right in your browser**: https://windseed.app/chatgpt-history-search?utm_source=github&utm_medium=readme&utm_campaign=obsidian_export_cli_lite
- **All WindSeed apps & utilities**: https://windseed.app/apps?utm_source=github&utm_medium=readme&utm_campaign=obsidian_export_cli_lite

## Related Tools

- **ChatGPT History Search**: search exported conversations in-browser — https://windseed.app/chatgpt-history-search
- **Free Remote Site Audit MCP**: `https://mcp.windtask.com/mcp` ([docs](https://mcp.windtask.com/))
