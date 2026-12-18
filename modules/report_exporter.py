
import json

from pathlib import Path
from datetime import datetime, timezone

from modules.fastqc_parser import parse_fastqc
from modules.fastqc_metrics import extract_advanced_metrics


def export_reports(
    zip_path,
    assessment,
    ai_result=None,
    output_dir="results/qc"
):
    """Export FastQC results as JSON and Markdown reports."""

    output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc)

    sample_name = Path(zip_path).stem

    filename = (
        f"{sample_name}_"
        f"{timestamp.strftime('%Y%m%d_%H%M%S_%f')}"
    )

    # Retrieve scientific measurements
    report = parse_fastqc(zip_path)
    metrics = extract_advanced_metrics(zip_path)

    # Combine all report components
    data = {
        "application": "Genomaniac",
        "version": "0.0.3",
        "generated_at": timestamp.isoformat(),
        "source": Path(zip_path).name,
        "basic_statistics": report["basic_statistics"],
        "module_statuses": report["modules"],
        "quantitative_metrics": metrics,
        "assessment": assessment,
        "ai_result": ai_result
    }

    # Export the JSON report
    json_path = output_dir / f"{filename}.json"

    json_path.write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )

    # Build the Markdown report
    lines = [
        "# Genomaniac - FastQC Report",
        "",
        f"Generated: {data['generated_at']}",
        f"Source: {data['source']}",
        "",
        "## Quality Assessment",
        "",
        f"Overall status: {assessment['overall_status']}",
        "",
        "## Basic Statistics",
        "",
    ]

    for key, value in report["basic_statistics"].items():
        lines.append(f"- {key}: {value}")

    lines.extend([
        "",
        "## FastQC Module Results",
        "",
        "| Module | Status |",
        "|---|---|"
    ])

    for module, status in report["modules"].items():
        lines.append(f"| {module} | {status} |")

    lines.extend(["", "## Findings", ""])

    for finding in assessment["findings"]:
        lines.extend([
            f"### {finding['module']}",
            "",
            f"- Severity: {finding['severity']}",
            f"- Evidence: {finding['evidence']}",
            f"- Recommendation: {finding['recommendation']}",
            ""
        ])

    lines.extend(["## Recommendations", ""])

    for action in assessment["recommendations"]:
        lines.append(f"- {action}")

    lines.extend(["", "## AI Interpretation", ""])

    if ai_result:
        lines.append(f"Model: {ai_result['model']}")
        lines.append("")
        lines.append(ai_result["interpretation"])
    else:
        lines.append("AI interpretation was not included.")

    lines.extend([
        "",
        "## Disclaimer",
        "",
        "Quality findings require experimental context "
        "and human verification."
    ])

    # Export the Markdown report
    markdown_path = output_dir / f"{filename}.md"

    markdown_path.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    return {
        "json_report": str(json_path),
        "markdown_report": str(markdown_path)
    }
