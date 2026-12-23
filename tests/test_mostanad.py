import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import mostanad as m


class MostanadTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "projects"
        self.card = Path(temp.name) / "card"
        (self.card / "DCIM").mkdir(parents=True)
        (self.card / "DCIM" / "A.mp4").write_bytes(b"one")
        (self.card / "B.mp4").write_bytes(b"two")
        (self.card / ".hidden").write_bytes(b"x")
        self.project = m.new(self.root, "film", "عنوان")

    def test_new(self):
        pitch = (self.project / "01_research/pitch.md").read_text(encoding="utf-8")
        self.assertIn("عنوان", pitch)
        self.assertNotIn("{{", pitch)
        with self.assertRaises(m.ToolError):
            m.new(self.root, "film")
        with self.assertRaises(m.ToolError):
            m.new(self.root, "../bad")

    def test_every_template_is_placed(self):
        self.assertEqual({p.name for p in (m.REPO / "templates").iterdir()}, set(m.PLACES))

    def test_ingest_skips_duplicates_and_never_overwrites(self):
        self.assertEqual(m.ingest(self.root, "film", self.card, "a"), (2, 0))
        self.assertEqual(m.ingest(self.root, "film", self.card, "a"), (0, 2))
        (self.card / "B.mp4").write_bytes(b"new clip, same name")
        self.assertEqual(m.ingest(self.root, "film", self.card, "a"), (1, 1))
        clips = sorted(p.read_bytes() for p in self.project.rglob("B*.mp4"))
        self.assertEqual(clips, [b"new clip, same name", b"two"])
        self.assertEqual(m.verify(self.root, "film"), (3, []))

    def test_verify_finds_damage_and_loss(self):
        m.ingest(self.root, "film", self.card, "a")
        next(self.project.rglob("A.mp4")).write_bytes(b"bad")
        next(self.project.rglob("B.mp4")).unlink()
        self.assertEqual(len(m.verify(self.root, "film")[1]), 2)

    def test_ingest_refuses_overlapping_source(self):
        with self.assertRaises(m.ToolError):
            m.ingest(self.root, "film", self.project, "a")

    def test_status(self):
        path = self.project / "checklists/01-idea-research.md"
        text = path.read_text(encoding="utf-8").replace("[ ]", "[x]", 2)
        path.write_text(text, encoding="utf-8")
        budget = self.project / "02_preproduction/budget.csv"
        budget.write_text("بخش,شرح,برآورد,هزینه واقعی\nا,ب,۱۰۰۰,250\n", encoding="utf-8-sig")
        report = m.status(self.root, "film")
        self.assertIn("2 از 7", report)
        self.assertIn("مانده 750", report)


if __name__ == "__main__":
    unittest.main()
