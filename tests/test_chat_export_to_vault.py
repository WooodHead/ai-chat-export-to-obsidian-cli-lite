import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from chat_export_to_vault import convert_export  # noqa: E402

FIXTURES = SCRIPTS_DIR / "fixtures"


class ChatExportToVaultTests(unittest.TestCase):
    def test_chatgpt_follows_active_branch_and_skips_system_and_abandoned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vault"
            summary = convert_export(
                input_path=FIXTURES / "sample_chatgpt_export.json",
                output_dir=out,
                min_messages=2,
            )
            self.assertEqual(summary["format"], "chatgpt")
            self.assertEqual(summary["exported_count"], 1)
            self.assertEqual(summary["skipped_count"], 1)

            note_path = out / summary["items"][0]["rel_path"]
            content = note_path.read_text(encoding="utf-8")
            self.assertIn("source: chatgpt", content)
            self.assertIn("CREATE INDEX idx_items_status_created", content)
            self.assertIn("ai/coding", content)
            self.assertNotIn("You are a helpful assistant.", content)
            self.assertNotIn("Abandoned draft branch", content)

            index_md = (out / "INDEX.md").read_text(encoding="utf-8")
            self.assertIn("SQLite Indexing & Query Review", index_md)
            self.assertNotIn("Single Ping", index_md)

    def test_claude_export_handles_text_and_content_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vault"
            summary = convert_export(
                input_path=FIXTURES / "sample_claude_export.json",
                output_dir=out,
            )
            self.assertEqual(summary["format"], "claude")
            self.assertEqual(summary["exported_count"], 1)

            note_path = out / summary["items"][0]["rel_path"]
            content = note_path.read_text(encoding="utf-8")
            self.assertIn("source: claude", content)
            self.assertIn("Q4 Research Synthesis & Executive Memo", content)
            self.assertIn("Onboarding clarity drives first-week retention.", content)
            self.assertIn("ai/research", content)
            self.assertIn("ai/writing", content)

    def test_dry_run_writes_no_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vault"
            summary = convert_export(
                input_path=FIXTURES / "sample_chatgpt_export.json",
                output_dir=out,
                dry_run=True,
            )
            self.assertEqual(summary["exported_count"], 2)
            self.assertFalse(out.exists())

    def test_min_messages_and_custom_tag_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "vault"
            summary = convert_export(
                input_path=FIXTURES / "sample_chatgpt_export.json",
                output_dir=out,
                tag_prefix="notes/",
                min_messages=3,
            )
            self.assertEqual(summary["exported_count"], 1)
            self.assertTrue(all(t.startswith("notes/") for t in summary["items"][0]["tags"]))


if __name__ == "__main__":
    unittest.main()
