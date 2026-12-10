import importlib.util, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_skills", ROOT / "scripts" / "check_skills.py")
cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)


class Catalog(unittest.TestCase):
    def test_catalog_has_skills(self):
        self.assertGreater(len(cs.skills()), 0)

    def test_every_skill_is_valid(self):
        errs = [e for f in cs.skills() for e in cs.check_skill(f)]
        self.assertEqual(errs, [])

    def test_readme_matches_directories(self):
        self.assertEqual(cs.check_readme([f.parent.name for f in cs.skills()]), [])


if __name__ == "__main__":
    unittest.main()
