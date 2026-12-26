#!/usr/bin/env python3
"""
Convert ChatGPT or Claude JSON exports into Obsidian / Notion Markdown notes.

Uses only the Python 3 standard library. Runs 100% offline with zero network calls.
Supports:
  - OpenAI ChatGPT `conversations.json` (walks `mapping` tree from `current_node`)
  - Anthropic Claude `conversations.json` (reads `chat_messages` arrays)
Outputs:
  - Date-grouped Markdown files (`YYYY-MM/YYYY-MM-DD-slug.md`) with YAML frontmatter
  - A searchable `INDEX.md` listing every exported note, source, date, and tags
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUTO_TAG_RULES: dict[str, tuple[str, ...]] = {
    "coding": (
        "python",
        "typescript",
        "javascript",
        "sql",
        "api",
        "docker",
        "git",
        "refactor",
        "bug",
        "```",
    ),
    "research": (
        "paper",
        "study",
        "citation",
        "source",
        "literature",
        "compare",
        "synthesis",
        "evidence",
    ),
    "writing": (
        "memo",
        "draft",
        "rewrite",
        "tone",
        "newsletter",
        "essay",
        "headline",
        "summary",
    ),
    "data": (
        "csv",
        "excel",
        "spreadsheet",
        "formula",
        "cohort",
        "metric",
        "chart",
        "regression",
    ),
    "product": (
        "prd",
        "roadmap",
        "onboarding",
        "pricing",
        "user interview",
        "feature",
        "spec",
    ),
    "email": (
        "subject line",
        "cold email",
        "follow-up",
        "reply",
        "inbox",
        "deliverability",
    ),
    "planning": (
        "checklist",
        "schedule",
        "milestone",
        "deadline",
        "priority",
        "retrospective",
    ),
}


def slugify(text: str, max_len: int = 56) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "untitled").lower()).strip("-")
    if not cleaned:
        cleaned = "untitled"
    return cleaned[:max_len].rstrip("-") or "untitled"


def parse_timestamp(raw: Any) -> datetime:
    if isinstance(raw, (int, float)) and raw > 0:
        return datetime.fromtimestamp(float(raw), tz=timezone.utc)
    if isinstance(raw, str) and raw.strip():
        s = raw.strip().replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(s)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return datetime(1970, 1, 1, tzinfo=timezone.utc)


def yaml_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{escaped}"'


def extract_chatgpt_messages(conv: dict[str, Any]) -> list[dict[str, str]]:
    mapping = conv.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        return []

    chain: list[dict[str, Any]] = []
    node_id = conv.get("current_node")
    visited: set[str] = set()

    if isinstance(node_id, str) and node_id in mapping:
        while node_id and node_id in mapping and node_id not in visited:
            visited.add(node_id)
            node = mapping[node_id]
            chain.append(node)
            node_id = node.get("parent")
        chain.reverse()
    else:
        nodes = list(mapping.values())
        nodes.sort(
            key=lambda n: (n.get("message") or {}).get("create_time") or 0.0
        )
        chain = nodes

    messages: list[dict[str, str]] = []
    for node in chain:
        msg = node.get("message")
        if not isinstance(msg, dict):
            continue
        author = msg.get("author") or {}
        role = str(author.get("role") or "").lower()
        if role not in ("user", "assistant"):
            continue
        content = msg.get("content") or {}
        parts = content.get("parts")
        text_chunks: list[str] = []
        if isinstance(parts, list):
            for part in parts:
                if isinstance(part, str) and part.strip():
                    text_chunks.append(part.strip())
                elif isinstance(part, dict) and isinstance(part.get("text"), str):
                    txt = part["text"].strip()
                    if txt:
                        text_chunks.append(txt)
        elif isinstance(content.get("text"), str) and content["text"].strip():
            text_chunks.append(content["text"].strip())

        body = "\n\n".join(text_chunks).strip()
        if body:
            messages.append(
                {
                    "role": role,
                    "text": body,
                    "time": parse_timestamp(msg.get("create_time")).strftime("%Y-%m-%d %H:%M UTC")
                    if msg.get("create_time")
                    else "",
                }
            )
    return messages


def extract_claude_messages(conv: dict[str, Any]) -> list[dict[str, str]]:
    raw_messages = conv.get("chat_messages")
    if not isinstance(raw_messages, list):
        return []
    messages: list[dict[str, str]] = []
    for msg in raw_messages:
        if not isinstance(msg, dict):
            continue
        sender = str(msg.get("sender") or msg.get("role") or "").lower()
        if sender in ("human", "user"):
            role = "user"
        elif sender in ("assistant", "claude"):
            role = "assistant"
        else:
            continue

        body = ""
        if isinstance(msg.get("text"), str) and msg["text"].strip():
            body = msg["text"].strip()
        elif isinstance(msg.get("content"), list):
            chunks: list[str] = []
            for block in msg["content"]:
                if isinstance(block, dict) and block.get("type") == "text":
                    txt = str(block.get("text") or "").strip()
                    if txt:
                        chunks.append(txt)
            body = "\n\n".join(chunks)

        if body:
            messages.append(
                {
                    "role": role,
                    "text": body,
                    "time": parse_timestamp(msg.get("created_at")).strftime("%Y-%m-%d %H:%M UTC")
                    if msg.get("created_at")
                    else "",
                }
            )
    return messages


def detect_format(data: Any, requested: str) -> str:
    if requested != "auto":
        return requested
    sample = data[0] if isinstance(data, list) and data else (data if isinstance(data, dict) else {})
    if isinstance(sample, dict):
        if "mapping" in sample:
            return "chatgpt"
        if "chat_messages" in sample:
            return "claude"
    raise ValueError("Could not detect export format. Pass --format chatgpt or --format claude.")


def infer_tags(title: str, messages: list[dict[str, str]], prefix: str) -> list[str]:
    corpus = (title + "\n" + "\n".join(m["text"] for m in messages)).lower()
    tags: list[str] = []
    for tag, keywords in AUTO_TAG_RULES.items():
        if any(kw in corpus for kw in keywords):
            tags.append(f"{prefix}{tag}")
    return tags or [f"{prefix}general"]


def normalize_conversations(data: Any, fmt: str) -> list[dict[str, Any]]:
    items = data if isinstance(data, list) else [data]
    normalized: list[dict[str, Any]] = []
    for idx, conv in enumerate(items, 1):
        if not isinstance(conv, dict):
            continue
        if fmt == "chatgpt":
            conv_id = str(conv.get("id") or conv.get("conversation_id") or f"chatgpt-{idx}")
            title = str(conv.get("title") or "Untitled Conversation").strip() or "Untitled Conversation"
            created = parse_timestamp(conv.get("create_time") or conv.get("update_time"))
            messages = extract_chatgpt_messages(conv)
        else:
            conv_id = str(conv.get("uuid") or conv.get("id") or f"claude-{idx}")
            title = str(conv.get("name") or conv.get("title") or "Untitled Conversation").strip() or "Untitled Conversation"
            created = parse_timestamp(conv.get("created_at") or conv.get("updated_at"))
            messages = extract_claude_messages(conv)

        normalized.append(
            {
                "id": conv_id,
                "source": fmt,
                "title": title,
                "created": created,
                "messages": messages,
            }
        )
    return normalized


def render_markdown(note: dict[str, Any], tags: list[str]) -> str:
    date_iso = note["created"].strftime("%Y-%m-%d")
    tag_lines = "\n".join(f"  - {t}" for t in tags)
    lines = [
        "---",
        f"title: {yaml_quote(note['title'])}",
        f"source: {note['source']}",
        f"date: {date_iso}",
        f"conversation_id: {yaml_quote(note['id'])}",
        f"message_count: {len(note['messages'])}",
        "tags:",
        tag_lines,
        "---",
        "",
        f"# {note['title']}",
        "",
    ]
    for msg in note["messages"]:
        heading = "User" if msg["role"] == "user" else "Assistant"
        ts_suffix = f" ({msg['time']})" if msg["time"] else ""
        lines.append(f"## {heading}{ts_suffix}")
        lines.append("")
        lines.append(msg["text"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def convert_export(
    input_path: Path,
    output_dir: Path,
    fmt: str = "auto",
    tag_prefix: str = "ai/",
    min_messages: int = 1,
    dry_run: bool = False,
) -> dict[str, Any]:
    raw_data = json.loads(input_path.read_text(encoding="utf-8"))
    resolved_fmt = detect_format(raw_data, fmt)
    notes = normalize_conversations(raw_data, resolved_fmt)

    exported: list[dict[str, Any]] = []
    skipped = 0
    seen_paths: set[str] = set()

    for note in sorted(notes, key=lambda n: n["created"], reverse=True):
        if len(note["messages"]) < min_messages:
            skipped += 1
            continue
        date_obj = note["created"]
        month_dir = date_obj.strftime("%Y-%m")
        date_str = date_obj.strftime("%Y-%m-%d")
        base_name = f"{date_str}-{slugify(note['title'])}"
        rel_path = f"{month_dir}/{base_name}.md"
        counter = 2
        while rel_path in seen_paths:
            rel_path = f"{month_dir}/{base_name}-{counter}.md"
            counter += 1
        seen_paths.add(rel_path)

        tags = infer_tags(note["title"], note["messages"], tag_prefix)
        md_content = render_markdown(note, tags)

        if not dry_run:
            target = output_dir / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(md_content, encoding="utf-8")

        exported.append(
            {
                "title": note["title"],
                "date": date_str,
                "source": note["source"],
                "messages": len(note["messages"]),
                "tags": tags,
                "rel_path": rel_path,
            }
        )

    index_lines = [
        "# AI Conversation Vault Index",
        "",
        f"- Source format: `{resolved_fmt}`",
        f"- Exported notes: **{len(exported)}**",
        f"- Skipped conversations (< {min_messages} messages): {skipped}",
        "",
        "| Date | Title | Source | Messages | Tags |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for item in exported:
        safe_title = item["title"].replace("|", "\\|")
        tag_str = ", ".join(item["tags"])
        index_lines.append(
            f"| {item['date']} | [{safe_title}]({item['rel_path']}) | {item['source']} | {item['messages']} | {tag_str} |"
        )
    index_text = "\n".join(index_lines).rstrip() + "\n"

    if not dry_run:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "INDEX.md").write_text(index_text, encoding="utf-8")

    return {
        "format": resolved_fmt,
        "exported_count": len(exported),
        "skipped_count": skipped,
        "items": exported,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert ChatGPT or Claude JSON exports into Obsidian/Notion Markdown notes."
    )
    parser.add_argument("--input", required=True, help="Path to conversations.json export file")
    parser.add_argument("--output", required=True, help="Destination directory for Markdown vault")
    parser.add_argument(
        "--format",
        choices=("auto", "chatgpt", "claude"),
        default="auto",
        help="Input JSON format (default: auto)",
    )
    parser.add_argument(
        "--tag-prefix",
        default="ai/",
        help="Prefix for inferred YAML tags (default: ai/)",
    )
    parser.add_argument(
        "--min-messages",
        type=int,
        default=1,
        help="Skip conversations with fewer than N messages (default: 1)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and print summary without writing Markdown files",
    )
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"Input file not found: {in_path}", file=sys.stderr)
        return 2

    try:
        summary = convert_export(
            input_path=in_path,
            output_dir=Path(args.output),
            fmt=args.format,
            tag_prefix=args.tag_prefix,
            min_messages=max(1, args.min_messages),
            dry_run=args.dry_run,
        )
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"Conversion error: {exc}", file=sys.stderr)
        return 1

    action = "Would export" if args.dry_run else "Exported"
    print(
        f"{action} {summary['exported_count']} {summary['format']} conversations "
        f"(skipped {summary['skipped_count']})."
    )
    for item in summary["items"]:
        print(f"  - {item['rel_path']} ({item['messages']} msgs) [{', '.join(item['tags'])}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
