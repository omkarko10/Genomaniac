
import hashlib
import json
import re
import tempfile
import zipfile

from datetime import datetime, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from modules.fastqc_parser import parse_fastqc
from modules.fastqc_metrics import extract_advanced_metrics
from modules.qc_assessor import assess_fastqc
from modules.qc_interpreter import interpret_fastqc


# Page configuration

st.set_page_config(
    page_title="Genomaniac",
    page_icon="🧬",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent

DEMO_REPORT = (
    BASE_DIR / "sample_data/fastqc/demo_reads_fastqc.zip"
)

MAX_UPLOAD_SIZE = 20 * 1024 * 1024
MAX_UNCOMPRESSED_SIZE = 100 * 1024 * 1024


# Dashboard styling

st.markdown("""
<style>
.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="stMetric"] {
    background-color: #111C2E;
    border: 1px solid #263449;
    padding: 16px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    font-size: 1.8rem;
}

[data-testid="stMetricLabel"] {
    color: #94A3B8;
}

h1 {
    letter-spacing: -1px;
}

h2 {
    font-size: 1.4rem;
}

.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# Session state

defaults = {
    "results": None,
    "dataset_id": None,
    "ai_result": None,
    "analysis_time": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def clear_results():
    """Clear the current analysis."""

    st.session_state.results = None
    st.session_state.ai_result = None
    st.session_state.analysis_time = None


# FastQC validation

def validate_report(report_path):
    """Check the ZIP archive before processing."""

    report_path = Path(report_path)

    if not report_path.is_file():
        raise FileNotFoundError(
            "FastQC report is unavailable."
        )

    if report_path.stat().st_size > MAX_UPLOAD_SIZE:
        raise ValueError(
            "File exceeds the 20 MB limit."
        )

    with zipfile.ZipFile(report_path) as archive:

        members = archive.infolist()

        total_size = sum(
            item.file_size for item in members
        )

        if total_size > MAX_UNCOMPRESSED_SIZE:
            raise ValueError(
                "Uncompressed report is too large."
            )

        if len(members) > 2000:
            raise ValueError(
                "ZIP archive contains too many files."
            )

        names = archive.namelist()

        data_files = [
            name for name in names
            if name.endswith("/fastqc_data.txt")
        ]

        summary_files = [
            name for name in names
            if name.endswith("/summary.txt")
        ]

        if len(data_files) != 1 or len(summary_files) != 1:
            raise ValueError(
                "Please provide a valid single-sample "
                "FastQC ZIP report."
            )

        for item in members:

            if item.flag_bits & 1:
                raise ValueError(
                    "Encrypted ZIP files are not supported."
                )


def analyse_report(report_path):
    """Run the existing FastQC analysis modules."""

    return {
        "report": parse_fastqc(report_path),
        "metrics": extract_advanced_metrics(report_path),
        "assessment": assess_fastqc(report_path)
    }


def process_dataset(source, uploaded_file, processor):
    """Process the selected FastQC report."""

    if source == "Try demo dataset":

        validate_report(DEMO_REPORT)

        return processor(DEMO_REPORT)

    if uploaded_file is None:
        raise ValueError(
            "Please upload a FastQC report."
        )

    if uploaded_file.size > MAX_UPLOAD_SIZE:
        raise ValueError(
            "File exceeds the 20 MB limit."
        )

    with tempfile.TemporaryDirectory() as directory:

        report_path = (
            Path(directory) / "uploaded_fastqc.zip"
        )

        report_path.write_bytes(
            uploaded_file.getvalue()
        )

        validate_report(report_path)

        return processor(report_path)


# Display helpers

def format_number(value):

    try:
        return f"{int(value):,}"

    except (ValueError, TypeError):
        return str(value)


def add_unit(value, unit):

    if value is None or value == "N/A":
        return "N/A"

    return f"{value}{unit}"


# QC status chart

def display_status_chart(counts):

    data = pd.DataFrame({
        "Status": ["PASS", "WARN", "FAIL"],
        "Modules": [
            counts.get("PASS", 0),
            counts.get("WARN", 0),
            counts.get("FAIL", 0)
        ]
    })

    chart = alt.Chart(data).mark_bar(
        cornerRadiusEnd=5,
        size=30
    ).encode(
        x=alt.X(
            "Modules:Q",
            title="Number of modules",
            scale=alt.Scale(zero=True),
            axis=alt.Axis(
                tickMinStep=1,
                format="d"
            )
        ),
        y=alt.Y(
            "Status:N",
            sort=["PASS", "WARN", "FAIL"],
            title=None
        ),
        color=alt.Color(
            "Status:N",
            scale=alt.Scale(
                domain=["PASS", "WARN", "FAIL"],
                range=[
                    "#22C55E",
                    "#EAB308",
                    "#EF4444"
                ]
            ),
            legend=None
        ),
        tooltip=["Status", "Modules"]
    ).properties(height=150)

    st.altair_chart(
        chart,
        use_container_width=True
    )


# Overview tab

def display_overview(report, metrics, assessment):

    counts = assessment["status_counts"]

    col1, col2, col3 = st.columns(3)

    col1.metric("Passed", counts.get("PASS", 0))
    col2.metric("Warnings", counts.get("WARN", 0))
    col3.metric("Failed", counts.get("FAIL", 0))

    display_status_chart(counts)

    st.subheader("Sequencing Statistics")

    stats = report["basic_statistics"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Reads",
        format_number(
            stats.get("Total Sequences", "N/A")
        )
    )

    col2.metric(
        "Read Length",
        add_unit(
            stats.get("Sequence length"),
            " bp"
        )
    )

    col3.metric(
        "GC Content",
        add_unit(stats.get("%GC"), "%")
    )

    col4.metric(
        "Total Bases",
        stats.get("Total Bases", "N/A")
    )

    st.subheader("Quantitative Metrics")

    quality = metrics.get("quality") or {}
    adapters = metrics.get("adapters") or {}
    duplication = metrics.get("duplication") or {}

    maximum_adapter = (
        adapters.get("maximum_adapter_content") or {}
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Mean Positional Phred Quality",
        quality.get(
            "mean_positional_quality", "N/A"
        )
    )

    col2.metric(
        "Maximum Adapter Content",
        add_unit(
            maximum_adapter.get("percentage"),
            "%"
        )
    )

    col3.metric(
        "Estimated Duplication",
        add_unit(
            duplication.get(
                "estimated_duplication_percentage"
            ),
            "%"
        )
    )

    st.subheader("FastQC Module Results")

    symbols = {
        "PASS": "🟢 PASS",
        "WARN": "🟡 WARN",
        "FAIL": "🔴 FAIL"
    }

    rows = [
        {
            "Module": module,
            "Status": symbols.get(status, status)
        }
        for module, status in report["modules"].items()
    ]

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True
    )


# Quality findings tab

def display_findings(assessment):

    st.subheader("Quality Findings")

    if not assessment["findings"]:
        st.success("No flagged quality findings.")

    for finding in assessment["findings"]:

        title = (
            f"{finding['severity']} — "
            f"{finding['module']}"
        )

        if finding["severity"] == "FAIL":
            st.error(title)

        else:
            st.warning(title)

        st.write(finding["evidence"])

        st.caption(
            "Recommendation: "
            + finding["recommendation"]
        )

    st.subheader("Recommended Next Steps")

    recommendations = assessment.get(
        "recommendations", []
    )

    if recommendations:

        for recommendation in recommendations:
            st.markdown(f"- {recommendation}")

    else:
        st.info(
            "No specific corrective actions were flagged."
        )

    if assessment.get("missing_metrics"):
        st.warning(
            "Some quantitative metrics are unavailable."
        )

    with st.expander("Raw assessment data"):
        st.json(assessment)


# AI interpretation tab

def display_ai_report(source, uploaded_file):
    """Display a saved demo or generate a visitor-funded AI report."""

    from functools import partial
    from modules.qc_interpreter import interpret_fastqc_with_key

    st.subheader("AI-Assisted Interpretation")
    st.caption("Powered by Google Gemini")

    if st.session_state.ai_result is None:
        if source == "Try demo dataset":

            st.info(
                "Explore a pre-generated Gemini report. "
                "No live API request is required."
            )

            if st.button(
                "View AI Interpretation",
                type="primary",
                key="view_demo_ai"
            ):

                try:
                    saved_path = DEMO_REPORT.with_name(
                        "demo_ai_report.json"
                    )

                    result = json.loads(
                        saved_path.read_text(
                            encoding="utf-8"
                        )
                    )

                    actual_hash = hashlib.sha256(
                        DEMO_REPORT.read_bytes()
                    ).hexdigest()

                    if result["dataset_sha256"] != actual_hash:
                        raise ValueError(
                            "Demo report does not match dataset."
                        )

                    result["interpretation"] = (
                        "**Pre-generated AI example**"
                        + "\n\n"
                        + "This report describes synthetic data. "
                        + "Possible biological causes are hypothetical. "
                        + "Adapter positions indicate the measured "
                        + "maximum, not necessarily the onset."
                        + "\n\n"
                        + result["interpretation"]
                    )

                    result["generation_mode"] = "pre_generated"

                    st.session_state.ai_result = result

                except Exception:
                    st.error(
                        "The saved demo interpretation "
                        "is unavailable."
                    )


        elif source == "Upload FastQC report":

            st.markdown("### Generate your AI report")

            st.write(
                "Use your own Gemini API key to generate an "
                "interpretation of your FastQC results."
            )

            st.markdown(
                "[Get a Gemini API key from Google AI Studio]"
                "(https://aistudio.google.com/apikey)"
            )

            st.info(
                "Your key is submitted to the Genomaniac server "
                "and used to contact Google Gemini. "
                "The application does not intentionally save it "
                "to disk or include it in exported reports. "
                "Your Google project quota and billing terms apply."
            )

            with st.form(
                "visitor_ai_form",
                clear_on_submit=True
            ):

                api_key = st.text_input(
                    "Gemini API key",
                    type="password",
                    placeholder="Paste your Gemini API key",
                    max_chars=512
                )

                consent = st.checkbox(
                    "I agree to send extracted FastQC statistics "
                    "and findings to Google Gemini. I confirm "
                    "that this data is suitable for external sharing."
                )

                submitted = st.form_submit_button(
                    "Generate AI Interpretation",
                    type="primary"
                )

            if submitted:

                if not api_key.strip():
                    st.warning("Please enter your Gemini API key.")

                elif not consent:
                    st.warning(
                        "Please confirm data sharing before continuing."
                    )

                else:

                    try:

                        with st.spinner(
                            "Generating your AI interpretation..."
                        ):

                            processor = partial(
                                interpret_fastqc_with_key,
                                api_key=api_key.strip(),
                                model="gemini-3.5-flash-lite"
                            )

                            result = process_dataset(
                                source,
                                uploaded_file,
                                processor
                            )

                            result["generation_mode"] = "live"

                            st.session_state.ai_result = result

                    except Exception:

                        st.error(
                            "Could not generate the AI report. "
                            "Check your API key, model access and "
                            "available quota, then try again."
                        )

                        st.info(
                            "Your offline quality assessment "
                            "and downloads remain available."
                        )

    result = st.session_state.ai_result

    if result is not None:

        mode = result.get("generation_mode", "live")

        if mode == "pre_generated":

            st.success("Saved AI interpretation loaded.")

            st.caption(
                "Pre-generated example. "
                "No API tokens consumed by this request."
            )

        else:

            st.success("Live AI interpretation generated.")

        st.caption(
            f"Model: {result.get('model', 'Unknown')}"
        )

        st.text(result["interpretation"])

        st.divider()

        st.subheader(
            "Original Generation Token Usage"
            if mode == "pre_generated"
            else "Token Usage"
        )

        usage = result.get("token_usage", {})

        c1, c2, c3 = st.columns(3)

        c1.metric("Input", usage.get("input", "N/A"))
        c2.metric("Output", usage.get("output", "N/A"))
        c3.metric("Total", usage.get("total", "N/A"))

    st.caption(
        "AI interpretations require scientific verification."
    )



# Report generation

def build_export_data(results, ai_result, source_name):
    """Collect analysis results into one report."""

    return {
        "application": "Genomaniac",
        "version": "0.1.1",
        "analysed_at": st.session_state.analysis_time,
        "source": source_name,
        "basic_statistics": results["report"][
            "basic_statistics"
        ],
        "modules": results["report"]["modules"],
        "quantitative_metrics": results["metrics"],
        "assessment": results["assessment"],
        "ai_interpretation": (
            {
                "provider": ai_result.get("provider"),
                "model": ai_result.get("model"),
                "interpretation": ai_result.get(
                    "interpretation"
                ),
                "token_usage": ai_result.get(
                    "token_usage", {}
                )
            }
            if ai_result is not None else None
        ),
        "disclaimer": (
            "For research and educational use. "
            "Quality findings and AI interpretations "
            "require scientific verification."
        )
    }


def generate_markdown(data):
    """Convert structured analysis into Markdown."""

    assessment = data["assessment"]
    counts = assessment["status_counts"]

    lines = [
        "# Genomaniac - FastQC Report",
        "",
        f"Source: {data['source']}",
        f"Analysed: {data['analysed_at']}",
        f"Version: {data['version']}",
        "",
        "## Quality Assessment",
        "",
        f"Overall status: {assessment['overall_status']}",
        "",
        f"- Passed: {counts.get('PASS', 0)}",
        f"- Warnings: {counts.get('WARN', 0)}",
        f"- Failed: {counts.get('FAIL', 0)}",
        "",
        "## Basic Statistics",
        ""
    ]

    for key, value in data["basic_statistics"].items():
        lines.append(f"- {key}: {value}")

    lines.extend([
        "",
        "## FastQC Module Results",
        "",
        "| Module | Status |",
        "|---|---|"
    ])

    for module, status in data["modules"].items():

        module = str(module).replace("|", "\\|")
        status = str(status).replace("|", "\\|")

        lines.append(f"| {module} | {status} |")

    lines.extend([
        "",
        "## Quantitative Metrics",
        ""
    ])

    metrics = data["quantitative_metrics"]

    quality = metrics.get("quality") or {}
    adapters = metrics.get("adapters") or {}
    duplication = metrics.get("duplication") or {}

    maximum_adapter = (
        adapters.get("maximum_adapter_content") or {}
    )

    lines.extend([
        "- Mean positional Phred quality: "
        + str(quality.get(
            "mean_positional_quality", "N/A"
        )),
        "- Minimum mean quality: "
        + str(quality.get(
            "minimum_mean_quality", "N/A"
        )),
        "- Lowest quality position: "
        + str(quality.get(
            "lowest_quality_position", "N/A"
        )),
        "- Maximum adapter content: "
        + add_unit(
            maximum_adapter.get("percentage"), "%"
        ),
        "- Adapter: "
        + str(maximum_adapter.get("adapter", "N/A")),
        "- Maximum adapter position: "
        + str(maximum_adapter.get("position", "N/A")),
        "- Estimated duplication: "
        + add_unit(
            duplication.get(
                "estimated_duplication_percentage"
            ),
            "%"
        ),
        "",
        "## Quality Findings",
        ""
    ])

    if not assessment["findings"]:
        lines.append("No flagged quality findings.")

    for finding in assessment["findings"]:

        lines.extend([
            f"### {finding['module']}",
            "",
            f"- Severity: {finding['severity']}",
            f"- Evidence: {finding['evidence']}",
            f"- Recommendation: {finding['recommendation']}",
            ""
        ])

    lines.extend([
        "",
        "## Recommendations",
        ""
    ])

    for recommendation in assessment["recommendations"]:
        lines.append(f"- {recommendation}")

    if assessment.get("missing_metrics"):

        lines.extend([
            "",
            "## Missing Metrics",
            ""
        ])

        for metric in assessment["missing_metrics"]:
            lines.append(f"- {metric}")

    lines.extend([
        "",
        "## AI Interpretation",
        ""
    ])

    ai_result = data["ai_interpretation"]

    if ai_result is not None:

        lines.extend([
            f"Model: {ai_result.get('model', 'Unknown')}",
            "",
            ai_result.get("interpretation") or "",
            "",
            "### Token Usage",
            ""
        ])

        for key, value in ai_result.get(
            "token_usage", {}
        ).items():
            lines.append(f"- {key}: {value}")

    else:

        lines.append(
            "AI interpretation was not included."
        )

    lines.extend([
        "",
        "## Disclaimer",
        "",
        data["disclaimer"],
        "",
        "GitHub: https://github.com/omkarko10/Genomaniac"
    ])

    return "\n".join(lines)


# Export tab

def display_export(results, ai_result, source_name):
    """Provide downloadable analysis reports."""

    st.subheader("Download Reports")

    st.write(
        "Export the current quality assessment "
        "for documentation or downstream analysis."
    )

    data = build_export_data(
        results,
        ai_result,
        source_name
    )

    sample = results["assessment"].get(
        "sample", "sample"
    )

    safe_name = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        str(sample)
    )[:100]

    filename = f"genomaniac_{safe_name}"

    json_report = json.dumps(
        data,
        indent=4,
        ensure_ascii=False
    )

    markdown_report = generate_markdown(data)

    st.success(
        "Quality assessment and metrics included."
    )

    if ai_result is not None:

        st.success(
            "AI interpretation included."
        )

    else:

        st.info(
            "AI interpretation has not been generated. "
            "You can still download the offline report."
        )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### JSON Report")

        st.caption(
            "Structured data for scripts and pipelines."
        )

        st.download_button(
            label="Download JSON",
            data=json_report.encode("utf-8"),
            file_name=f"{filename}.json",
            mime="application/json",
            use_container_width=True,
            key="download_json"
        )

    with col2:

        st.markdown("### Markdown Report")

        st.caption(
            "Readable report for documentation."
        )

        st.download_button(
            label="Download Markdown",
            data=markdown_report.encode("utf-8"),
            file_name=f"{filename}.md",
            mime="text/markdown",
            use_container_width=True,
            key="download_markdown"
        )

    with st.expander("Preview Markdown Report"):

        st.markdown(
            markdown_report,
            unsafe_allow_html=False
        )

    with st.expander("Preview JSON Report"):

        st.json(data)


# Sidebar

st.sidebar.title("🧬 Genomaniac")
st.sidebar.caption("v0.1.1")

st.sidebar.markdown("### Data Source")

source = st.sidebar.radio(
    "Select dataset",
    [
        "Try demo dataset",
        "Upload FastQC report"
    ]
)

uploaded_file = None

if source == "Upload FastQC report":

    uploaded_file = st.sidebar.file_uploader(
        "FastQC ZIP report",
        type=["zip"]
    )

    st.sidebar.caption(
        "Maximum file size: 20 MB."
    )

else:

    st.sidebar.info(
        "Synthetic dataset containing 1,000 reads."
    )


# Identify the active dataset

if source == "Try demo dataset":

    dataset_id = "demo"

elif uploaded_file is not None:

    dataset_id = (
        uploaded_file.name,
        hashlib.sha256(
            uploaded_file.getvalue()
        ).hexdigest()
    )

else:

    dataset_id = None


if dataset_id != st.session_state.dataset_id:

    clear_results()

    st.session_state.dataset_id = dataset_id


# Sidebar controls

analyse = st.sidebar.button(
    "Analyse Report",
    type="primary",
    use_container_width=True
)

if st.sidebar.button(
    "Clear Results",
    use_container_width=True
):

    clear_results()


st.sidebar.divider()

st.sidebar.markdown(
    "[GitHub Repository]"
    "(https://github.com/omkarko10/Genomaniac)"
)

st.sidebar.caption(
    "Built for bioinformatics research and education."
)


# Main application

st.title("Genomaniac")

st.caption(
    "AI-assisted sequencing quality analysis"
)


if analyse:

    clear_results()

    try:

        with st.spinner(
            "Analysing sequencing quality..."
        ):

            results = process_dataset(
                source,
                uploaded_file,
                analyse_report
            )

            st.session_state.results = results

            st.session_state.analysis_time = (
                datetime.now(timezone.utc).isoformat()
            )

    except (
        OSError,
        ValueError,
        zipfile.BadZipFile
    ) as error:

        st.error(f"Analysis failed: {error}")

    except Exception:

        st.error(
            "Unable to process this FastQC report. "
            "Please check the file and try again."
        )


# Render analysis results

if st.session_state.results is not None:

    results = st.session_state.results

    report = results["report"]
    metrics = results["metrics"]
    assessment = results["assessment"]

    st.markdown("### Active Dataset")

    st.write(assessment["sample"])

    status = assessment["overall_status"]

    if status == "REVIEW_REQUIRED":

        st.error("Review Required")

    elif status == "REVIEW_RECOMMENDED":

        st.warning("Review Recommended")

    else:

        st.info(
            status.replace("_", " ").title()
        )

    overview, findings, ai_report, export = st.tabs([
        "Overview",
        "Quality Findings",
        "AI Report",
        "Export"
    ])

    with overview:

        display_overview(
            report,
            metrics,
            assessment
        )

    with findings:

        display_findings(assessment)

    with ai_report:

        display_ai_report(
            source,
            uploaded_file
        )

    with export:

        source_name = (
            DEMO_REPORT.name
            if source == "Try demo dataset"
            else uploaded_file.name
        )

        display_export(
            results,
            st.session_state.ai_result,
            source_name
        )

else:

    st.info(
        "Choose a dataset from the sidebar "
        "and click Analyse Report."
    )

    st.markdown("""
    ### Explore sequencing quality

    - Analyse FastQC reports without writing code.
    - Inspect sequencing statistics and quality metrics.
    - Identify quality issues and recommended next steps.
    - Generate AI-assisted scientific interpretations.
    - Download structured analysis reports.
    """)


# Footer

st.divider()

st.caption(
    "Genomaniac | Research and educational use. "
    "Quality findings require scientific verification."
)
