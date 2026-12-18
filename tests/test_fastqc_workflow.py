
import io
import json
import zipfile
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout

from modules.fastqc_parser import parse_fastqc
from modules.fastqc_metrics import extract_advanced_metrics
from modules.qc_assessor import assess_fastqc
from modules.prompt_builder import build_qc_prompt
from modules.qc_interpreter import interpret_fastqc
from modules.report_exporter import export_reports

from app import fastqc_mode


# Controlled FastQC test data
SUMMARY = """PASS\tBasic Statistics\tdemo.fastq
WARN\tPer base sequence quality\tdemo.fastq
FAIL\tAdapter Content\tdemo.fastq
PASS\tSequence Duplication Levels\tdemo.fastq
WARN\tPer sequence GC content\tdemo.fastq
"""

FASTQC_DATA = """##FastQC\t0.12.1
>>Basic Statistics\tpass
#Measure\tValue
Filename\tdemo.fastq
Total Sequences\t1000
Sequence length\t3
%GC\t50
>>END_MODULE
>>Per base sequence quality\twarn
#Base\tMean
1\t40.0
2-3\t25.0
>>END_MODULE
>>Adapter Content\tfail
#Position\tIllumina Universal Adapter
1\t0.0
2\t30.0
>>END_MODULE
>>Sequence Duplication Levels\tpass
#Total Deduplicated Percentage\t90.0
>>END_MODULE
>>Per sequence GC content\twarn
>>END_MODULE
"""


class TestFastQCWorkflow(unittest.TestCase):

    def setUp(self):

        # Create an isolated temporary directory
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.directory = Path(temp.name)

        self.zip_path = (
            self.directory / "demo_fastqc.zip"
        )

        # Generate a controlled FastQC ZIP fixture
        with zipfile.ZipFile(self.zip_path, "w") as archive:

            archive.writestr(
                "demo_fastqc/summary.txt",
                SUMMARY
            )

            archive.writestr(
                "demo_fastqc/fastqc_data.txt",
                FASTQC_DATA
            )

    def test_basic_parser(self):

        report = parse_fastqc(self.zip_path)

        self.assertEqual(
            report["basic_statistics"]["Total Sequences"],
            "1000"
        )

        self.assertEqual(
            report["status_counts"],
            {"PASS": 2, "WARN": 2, "FAIL": 1}
        )

    def test_missing_file(self):

        with self.assertRaises(FileNotFoundError):

            parse_fastqc(
                self.directory / "missing.zip"
            )

    def test_invalid_zip(self):

        invalid = self.directory / "invalid.zip"

        invalid.write_text("Not a ZIP archive")

        with self.assertRaises(ValueError):
            parse_fastqc(invalid)

    def test_missing_report_files(self):

        incomplete = self.directory / "incomplete.zip"

        with zipfile.ZipFile(incomplete, "w") as archive:
            archive.writestr("example.txt", "test")

        with self.assertRaises(ValueError):
            parse_fastqc(incomplete)

    def test_quantitative_metrics(self):

        metrics = extract_advanced_metrics(self.zip_path)

        self.assertAlmostEqual(
            metrics["quality"]["mean_positional_quality"],
            30.0
        )

        self.assertEqual(
            metrics["quality"]["minimum_mean_quality"],
            25.0
        )

        self.assertEqual(
            metrics["quality"]["regions_below_q30"],
            ["2-3"]
        )

        self.assertEqual(
            metrics["adapters"]
            ["maximum_adapter_content"]["percentage"],
            30.0
        )

        self.assertEqual(
            metrics["duplication"]
            ["estimated_duplication_percentage"],
            10.0
        )

    def test_quality_assessment(self):

        assessment = assess_fastqc(self.zip_path)

        self.assertEqual(
            assessment["overall_status"],
            "REVIEW_REQUIRED"
        )

        self.assertIn(
            "Evaluate adapter trimming and rerun FastQC.",
            assessment["recommendations"]
        )

    def test_prompt_builder(self):

        prompt = build_qc_prompt(self.zip_path)

        self.assertIn(
            '"Total Sequences": "1000"',
            prompt
        )

        self.assertIn(
            '"percentage": 30.0',
            prompt
        )

        self.assertNotIn("quality_profile", prompt)

        self.assertNotIn("demo.fastq", prompt)

    @patch("modules.qc_interpreter.generate_response")
    def test_ai_interpretation(self, mock_generate):

        mock_generate.return_value = {
            "provider": "gemini",
            "model": "test-model",
            "response": "Adapter contamination detected.",
            "input_tokens": 100,
            "output_tokens": 20,
            "total_tokens": 120
        }

        result = interpret_fastqc(self.zip_path)

        self.assertEqual(
            result["interpretation"],
            "Adapter contamination detected."
        )

        self.assertEqual(
            result["token_usage"]["total"],
            120
        )

        mock_generate.assert_called_once()

    def test_offline_report_export(self):

        assessment = assess_fastqc(self.zip_path)

        files = export_reports(
            self.zip_path,
            assessment,
            output_dir=self.directory / "reports"
        )

        json_path = Path(files["json_report"])

        markdown_path = Path(files["markdown_report"])

        self.assertTrue(json_path.is_file())
        self.assertTrue(markdown_path.is_file())

        data = json.loads(
            json_path.read_text(encoding="utf-8")
        )

        self.assertIsNone(data["ai_result"])

        self.assertEqual(
            data["assessment"]["overall_status"],
            "REVIEW_REQUIRED"
        )

    def test_ai_report_export(self):

        assessment = assess_fastqc(self.zip_path)

        ai_result = {
            "model": "test-model",
            "interpretation": "Mocked AI interpretation."
        }

        files = export_reports(
            self.zip_path,
            assessment,
            ai_result=ai_result,
            output_dir=self.directory / "reports"
        )

        markdown = Path(
            files["markdown_report"]
        ).read_text(encoding="utf-8")

        self.assertIn(
            "Mocked AI interpretation.",
            markdown
        )

        self.assertIn("test-model", markdown)

    @patch("app.interpret_fastqc")
    def test_offline_cli(self, mock_interpret):

        with redirect_stdout(io.StringIO()):

            status = fastqc_mode(
                self.zip_path,
                use_ai=False
            )

        self.assertEqual(status, 0)

        mock_interpret.assert_not_called()

    @patch("app.interpret_fastqc")
    def test_api_failure_fallback(self, mock_interpret):

        mock_interpret.side_effect = RuntimeError(
            "Simulated HTTP 503"
        )

        output_dir = self.directory / "fallback"

        with redirect_stdout(io.StringIO()):

            status = fastqc_mode(
                self.zip_path,
                use_ai=True,
                output_dir=output_dir
            )

        self.assertEqual(status, 1)

        reports = list(output_dir.glob("*.json"))

        self.assertEqual(len(reports), 1)

        data = json.loads(
            reports[0].read_text(encoding="utf-8")
        )

        self.assertIsNone(data["ai_result"])

        self.assertEqual(
            data["assessment"]["overall_status"],
            "REVIEW_REQUIRED"
        )


if __name__ == "__main__":
    unittest.main()
