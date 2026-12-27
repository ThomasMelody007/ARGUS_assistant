import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from argus_assistant.project_analysis import analyze_project,format_analysis

class ProjectAnalysisTests(unittest.TestCase):
    def test_static_report_never_runs_source_and_excludes_secrets(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();marker=root/"marker"
            (root/"good.py").write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
            (root/"bad.py").write_text("def broken(\n")
            (root/"token.py").write_text("bad code")
            (root/"readme.md").write_text("# Docs")
            report=analyze_project(root)
            self.assertEqual(report.available_files,3)
            self.assertEqual(report.python_reviewed,2)
            self.assertEqual(report.syntax_issues[0][0],"bad.py")
            self.assertEqual(dict(report.by_language),{"Python":2,"Markdown":1})
            self.assertFalse(marker.exists())
            self.assertIn("No code executed",format_analysis(report))
    def test_limits_and_oversize(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            for name in ("a","b","c"):
                (root/f"{name}.py").write_text("x=1\n")
            (root/"large.py").write_bytes(b"#"*(256*1024+1))
            with patch("argus_assistant.project_analysis.MAX_PYTHON_FILES",1):
                result=analyze_project(root)
            self.assertEqual(result.python_reviewed,1)
            self.assertEqual(result.python_omitted,3)
