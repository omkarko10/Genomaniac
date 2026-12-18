
from modules.fastqc_parser import parse_fastqc
from modules.fastqc_metrics import extract_advanced_metrics


def assess_fastqc(zip_path):
    """Evaluate FastQC results and suggest next steps."""

    report = parse_fastqc(zip_path)
    metrics = extract_advanced_metrics(zip_path)

    findings = []
    recommendations = []

    def add_finding(module, severity, evidence, action):

        findings.append({
            "module": module,
            "severity": severity,
            "evidence": evidence,
            "recommendation": action
        })

        if action not in recommendations:
            recommendations.append(action)

    # Adapter contamination
    adapters = metrics.get("adapters")

    if adapters:

        peak = adapters.get("maximum_adapter_content")

        if peak and adapters["status"] in ("WARN", "FAIL"):

            add_finding(
                "Adapter Content",
                adapters["status"],
                f"{peak['adapter']}: "
                f"{peak['percentage']}% maximum content "
                f"at position {peak['position']}.",
                "Evaluate adapter trimming and rerun FastQC."
            )

    # Positional sequence quality
    quality = metrics.get("quality")

    if quality:

        if quality["regions_below_q30"]:

            add_finding(
                "Per base sequence quality",
                "REVIEW",
                "Regions with mean quality below Q30: "
                + ", ".join(quality["regions_below_q30"]),
                "Inspect the quality profile and consider "
                "quality trimming where appropriate."
            )

    # Sequence duplication
    duplication = metrics.get("duplication")

    if duplication:

        if duplication["status"] in ("WARN", "FAIL"):

            add_finding(
                "Sequence Duplication Levels",
                duplication["status"],
                f"Estimated duplication: "
                f"{duplication['estimated_duplication_percentage']}%.",
                "Investigate library complexity and "
                "experiment-specific biological enrichment."
            )

    # Recommendations for other FastQC modules
    module_actions = {
        "Per base sequence content":
            "Investigate adapter contamination, sequence "
            "bias and library preparation.",

        "Per sequence GC content":
            "Compare the GC distribution with the "
            "expected organism and library type.",

        "Sequence Length Distribution":
            "Check whether variable read lengths are expected.",

        "Overrepresented sequences":
            "Investigate enriched sequences and their "
            "potential sources."
    }

    # Retain all warnings and failures
    for module, status in report["modules"].items():

        if status not in ("WARN", "FAIL"):
            continue

        already_reported = any(
            item["module"] == module
            and item["severity"] == status
            for item in findings
        )

        if not already_reported:

            action = module_actions.get(
                module,
                "Inspect the corresponding FastQC module."
            )

            add_finding(
                module,
                status,
                f"FastQC reported {status}.",
                action
            )

    # Record unavailable measurements
    missing_metrics = [
        name for name, value in metrics.items()
        if value is None
    ]

    if adapters and adapters.get(
        "maximum_adapter_content"
    ) is None:
        missing_metrics.append("adapter percentage")

    counts = report["status_counts"]

    if counts["FAIL"] > 0:
        overall_status = "REVIEW_REQUIRED"

    elif counts["WARN"] > 0 or findings:
        overall_status = "REVIEW_RECOMMENDED"

    elif missing_metrics or not report["modules"]:
        overall_status = "INSUFFICIENT_DATA"

    else:
        overall_status = "NO_FLAGGED_ISSUES"

    return {
        "sample": report["basic_statistics"].get(
            "Filename", report["source"]
        ),
        "overall_status": overall_status,
        "status_counts": counts,
        "findings": findings,
        "recommendations": recommendations,
        "missing_metrics": missing_metrics
    }
