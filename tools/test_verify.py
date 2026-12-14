import unittest

from tools import verify


class VerifyScriptTest(unittest.TestCase):
    def test_command_list_covers_documented_checks(self):
        commands = [" ".join(command[1:]) for command in verify.COMMANDS]
        self.assertEqual(
            commands,
            [
                "tools/organize_core.py --check",
                "tools/format_canon.py --check",
                "tools/audit_core.py",
                "tools/source_audit.py",
                "tools/audit_docs.py",
                "tools/normalize_templates.py --check",
                "tools/untyped_entries.py --check",
                "-m unittest discover -s tools -t .",
            ],
        )
        self.assertTrue(all(command[0] == verify.sys.executable for command in verify.COMMANDS))


if __name__ == "__main__":
    unittest.main()
