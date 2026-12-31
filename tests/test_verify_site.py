import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("verify_site", ROOT / "scripts" / "verify-site.py")
MOD = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MOD)


class VerifySiteTest(unittest.TestCase):
    def test_repo_passes_verification(self) -> None:
        self.assertEqual(MOD.verify(ROOT), [])


if __name__ == "__main__":
    unittest.main()
