import tempfile
import unittest
from pathlib import Path

from parsegen.exporters import export_parse_table_xlsx, export_parse_tree_svg
from parsegen.grammar import EPSILON, analyze, grammar_to_text


class GrammarPipelineTests(unittest.TestCase):
    def test_expression_grammar_pipeline_accepts_valid_input(self):
        result = analyze(
            """E -> E + T | T
T -> T * F | F
F -> ( E ) | id""",
            "id + id * id",
        )

        self.assertTrue(result.parse_success)
        self.assertEqual(result.conflicts, [])
        self.assertIn("E -> T E'", grammar_to_text(result.factored))
        self.assertEqual(result.first["E"], {"(", "id"})
        self.assertIn("+", result.follow["T"])
        self.assertEqual(result.parse_steps[-1].action, "Accept")

    def test_left_factoring_removes_common_prefix(self):
        result = analyze(
            """S -> i E t S e S | i E t S | a
E -> b""",
            "i b t a e a",
        )

        text = grammar_to_text(result.factored)
        self.assertIn("S_F1", text)
        self.assertIn(EPSILON, result.first["S_F1"])

    def test_conflict_detection_reports_ambiguous_table_cell(self):
        result = analyze(
            """S -> A | B
A -> a
B -> a""",
            "a",
        )

        self.assertGreaterEqual(len(result.conflicts), 1)
        nt, terminal, entries = result.conflicts[0]
        self.assertEqual((nt, terminal), ("S", "a"))
        self.assertEqual(len(entries), 2)

    def test_epsilon_follow_drives_parse_table(self):
        result = analyze(
            """S -> A b
A -> a A | epsilon""",
            "a a b",
        )

        self.assertTrue(result.parse_success)
        self.assertIn(EPSILON, result.first["A"])
        self.assertIn("b", result.follow["A"])

    def test_exports_create_files(self):
        result = analyze(
            """S -> A b
A -> a A | epsilon""",
            "a b",
        )
        with tempfile.TemporaryDirectory() as tmp:
            xlsx = Path(tmp) / "table.xlsx"
            svg = Path(tmp) / "tree.svg"
            export_parse_table_xlsx(xlsx, result.factored, result.parse_table)
            export_parse_tree_svg(svg, result.parse_tree)

            self.assertGreater(xlsx.stat().st_size, 1000)
            self.assertIn("<svg", svg.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
