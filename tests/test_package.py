import argparse
import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.configure import ASSETS, FILES, ROOT, build


class PackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output = Path(self.temporary.name) / "marketplace"

    def build(self, url="https://brain.example.invalid/mcp"):
        with contextlib.redirect_stdout(io.StringIO()):
            build(self.output, url)

    def test_bundle_preserves_skills_and_configures_only_explicit_endpoint(self):
        self.build()
        plugin = "plugins/brain-companion"
        expected = {f"{plugin}/{name}" for name in FILES + ASSETS} | {
            f"{plugin}/.claude-plugin/plugin.json", f"{plugin}/.mcp.json",
            f"{plugin}/.codex-plugin/plugin.json",
            ".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json",
        }
        actual = {path.relative_to(self.output).as_posix() for path in self.output.rglob("*") if path.is_file()}
        self.assertEqual(actual, expected)
        for name in actual:
            self.assertNotIn(b"brain.wilsondetorres.com", (self.output / name).read_bytes())
        for name in FILES + ASSETS:
            self.assertEqual((self.output / plugin / name).read_bytes(), (ROOT / "plugins/brain-workflows" / name).read_bytes())
        manifest = json.loads((self.output / plugin / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(set(manifest), {"name", "version", "author", "description", "mcpServers", "icon"})
        self.assertEqual(manifest["mcpServers"], "./.mcp.json")
        self.assertEqual(json.loads((self.output / plugin / ".mcp.json").read_text()), {
            "mcpServers": {"brain-companion": {"type": "http", "url": "https://brain.example.invalid/mcp"}},
        })
        for root, name, target in [(ROOT, "brain-workflows", "plugins/brain-workflows"), (self.output, "brain-companion", plugin)]:
            directory = root / target
            plugin_manifest = json.loads((directory / ".claude-plugin/plugin.json").read_text())
            codex_manifest = json.loads((directory / ".codex-plugin/plugin.json").read_text())
            self.assertEqual({k: v for k, v in plugin_manifest.items() if k != "icon"},
                             {k: v for k, v in codex_manifest.items() if k != "interface"})
            self.assertEqual(plugin_manifest["icon"], "./assets/logo.png")
            for field in ("logo", "composerIcon"):
                self.assertEqual(codex_manifest["interface"][field], plugin_manifest["icon"])
            logo = (directory / plugin_manifest["icon"]).read_bytes()
            self.assertEqual(logo[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(int.from_bytes(logo[16:20], "big"), int.from_bytes(logo[20:24], "big"))
            claude = json.loads((root / ".claude-plugin/marketplace.json").read_text())
            codex = json.loads((root / ".agents/plugins/marketplace.json").read_text())
            self.assertEqual(claude["name"], codex["name"])
            self.assertEqual(claude["plugins"], [{"name": name, "source": f"./{target}"}])
            self.assertEqual(codex["plugins"][0]["source"], {"source": "local", "path": f"./{target}"})
            self.assertEqual(codex["plugins"][0]["policy"], {"installation": "AVAILABLE", "authentication": "ON_INSTALL"})
        before = {name: (self.output / name).read_bytes() for name in expected}
        with self.assertRaises(FileExistsError):
            self.build("https://another.example.invalid/mcp")
        self.assertEqual(before, {name: (self.output / name).read_bytes() for name in expected})

    def test_mixed_client_profiles_in_both_packages(self):
        self.build()
        for directory in (ROOT / "plugins/brain-workflows", self.output / "plugins/brain-companion"):
            for host in ("claude", "codex"):
                manifest = json.loads((directory / f".{host}-plugin/plugin.json").read_text())
                self.assertEqual(manifest["version"], "0.5.0")
            for skill in ("capture", "recall", "review", "maintain"):
                instructions = (directory / f"skills/brain-{skill}/SKILL.md").read_text()
                for required in ("V2", "authenticated", "search", "inspect", "memoryId", "Legacy",
                                 "brain_status", "Scheduled MCP-only", "recorded", "Stop here for V2"):
                    self.assertIn(required.casefold(), instructions.casefold(), skill)
            capture = directory / "skills/brain-capture"
            instructions = (capture / "SKILL.md").read_text()
            v2, legacy = instructions.split("## Legacy capture only")
            for required in ("containsClientData: false", "observedAt", "Skip Jev", "idempotencyKey"):
                self.assertIn(required, v2)
            self.assertNotIn("assess_memory", v2)
            self.assertNotIn("`promote`", v2)
            for required in ("allowPrivateSynthesis", "expectedDestinationRevision", "assess_memory"):
                self.assertIn(required, legacy)
            outcomes = (capture / "references/write-outcomes.md").read_text()
            for required in ("external checkpoint before acknowledging", "progress.resolution.operationId",
                             "assessment.id", "RETENTION_DENIED", "KEY_REUSED"):
                self.assertIn(required, outcomes)

    def test_inbox_filing_requires_live_legacy_capability(self):
        self.build()
        for directory in (ROOT / "plugins/brain-workflows", self.output / "plugins/brain-companion"):
            skills = directory / "skills"
            for name in ("capture", "review", "maintain", "recall"):
                instruction = (skills / f"brain-{name}/SKILL.md").read_text()
                v2, legacy = instruction.split("## Legacy ", 1)
                self.assertNotIn("filingIntent", v2)
                self.assertNotIn("legacyInbox", v2)
                self.assertIn("brain_status.filing.legacyInbox", legacy)
            capture = (skills / "brain-capture/SKILL.md").read_text()
            for key in ('filingIntent: "auto"', 'filingIntent: "manual"', "expectedRevision: null",
                        "status: inbox", "confidence: verified", "review_reason", "00 Inbox/"):
                self.assertIn(key, capture)
            outcomes = (skills / "brain-capture/references/write-outcomes.md").read_text()
            for key in ("inspect(operationId)", "inspect(path)", "search", "filingResult", "applied",
                        "source revision", "external checkpoint"):
                self.assertIn(key, outcomes)
            review = (skills / "brain-review/references/review-actions.md").read_text()
            self.assertIn("legacyInbox", review)
            self.assertIn("filingIntent", review)

    def test_invalid_endpoints_do_not_create_output(self):
        for url in ("", "http://brain.invalid/mcp", "https:///mcp", "https://user:secret@brain.invalid/mcp",
                    "https://brain.invalid/mcp?token=secret", "https://brain.invalid/mcp#secret",
                    "https://brain.invalid:bad/mcp", "https://brain.invalid:0/mcp", "https://brain.invalid:99999/mcp",
                    "https://brain.invalid/\nmcp", "https://brain.invalid/\\mcp", "https://${BRAIN_HOST}/mcp",
                    "https://bad%20host/mcp", "https://brain.invalid/\x7fmcp"):
            with self.subTest(url=url), self.assertRaises(argparse.ArgumentTypeError):
                self.build(url)
            self.assertFalse(self.output.exists())
        result = subprocess.run([sys.executable, str(ROOT / "scripts/configure.py"), "--output", str(self.output)], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output.exists())

    def test_source_snapshot_and_hosted_connection_have_separate_scope(self):
        source = json.loads((ROOT / "source.json").read_text())
        self.assertEqual(set(source["files"]), set(FILES))
        directory = ROOT / "plugins/brain-workflows"
        self.assertEqual({p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}, set(FILES + ASSETS) | {".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".mcp.json"})
        for name, digest in source["files"].items():
            content = (directory / name).read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(), digest)
            self.assertNotRegex(content.decode(), r"/Users/|/home/box|wilsondetorres|brain-harness|Bearer |AUTO_ACCEPT")
        manifest = json.loads((directory / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(set(manifest), {"name", "version", "author", "description", "mcpServers", "icon"})
        self.assertEqual(manifest["mcpServers"], "./.mcp.json")
        self.assertIn("Owner-only preview", manifest["description"])
        self.assertEqual(json.loads((directory / ".mcp.json").read_text()), {
            "mcpServers": {"brain-companion": {"type": "http", "url": "https://brain.wilsondetorres.com/mcp"}},
        })


if __name__ == "__main__":
    unittest.main()
