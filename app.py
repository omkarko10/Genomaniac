from modules.report_exporter import export_reports
import argparse
import json
import sys
import zipfile

from modules.llm_client import generate_response
from modules.qc_assessor import assess_fastqc
from modules.qc_interpreter import interpret_fastqc
from modules.report_exporter import export_reports


PROJECT_NAME = "Genomaniac"
VERSION = "0.1.0"


def chat_mode():
    """Run the interactive bioinformatics assistant."""

    print("=" * 60)
    print(f"{PROJECT_NAME} | Version {VERSION}")
    print("Bioinformatics AI Assistant")
    print("Type 'exit' or 'quit' to close.")
    print("=" * 60)

    while True:

        try:
            prompt = input("\nGenomaniac > ").strip()

            if prompt.lower() in ("exit", "quit"):
                break

            if not prompt:
                print("Please enter a valid question.")
                continue

            print("\nGenerating AI response...\n")

            result = generate_response(prompt)

            print("AI Response:")
            print(result["response"])

            print("\n" + "-" * 60)
            print("Provider:", result["provider"])
            print("Model:", result["model"])
            print("Input tokens:", result["input_tokens"])
            print("Output tokens:", result["output_tokens"])
            print("Total tokens:", result["total_tokens"])
            print("-" * 60)

        except (ValueError, RuntimeError) as error:
            print("\nError:", error)

        except (KeyboardInterrupt, EOFError):
            break

    print("\nGenomaniac closed.")

    return 0


def fastqc_mode(zip_path, use_ai=False, output_dir=None):
    """Run FastQC assessment and optional report export."""

    print("=" * 60)
    print("GENOMANIAC - FASTQC ANALYSIS")
    print("=" * 60)

    # Perform offline assessment
    try:
        assessment = assess_fastqc(zip_path)

    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print("FastQC analysis failed:", error)
        return 1

    print("\nQuality Assessment:\n")
    print(json.dumps(assessment, indent=4))

    ai_result = None
    exit_code = 0

    # Optional AI interpretation
    if use_ai:

        print("\nGenerating AI interpretation...\n")

        try:
            ai_result = interpret_fastqc(zip_path)

            print(ai_result["interpretation"])

            print("\nProvider:", ai_result["provider"])
            print("Model:", ai_result["model"])

            print("\nToken Usage:")
            print(json.dumps(
                ai_result["token_usage"],
                indent=4
            ))

        except (
            RuntimeError,
            ValueError,
            OSError,
            zipfile.BadZipFile
        ) as error:

            print("\nAI interpretation unavailable:", error)
            print("Continuing with offline results.")

            exit_code = 1

    # Optional report export
    if output_dir:

        try:
            files = export_reports(
                zip_path=zip_path,
                assessment=assessment,
                ai_result=ai_result,
                output_dir=output_dir
            )

            print("\nReports saved successfully:")
            print("JSON:", files["json_report"])
            print("Markdown:", files["markdown_report"])

        except (
            OSError,
            ValueError,
            zipfile.BadZipFile
        ) as error:

            print("Report export failed:", error)
            return 1

    if exit_code == 0:
        print("\nAnalysis complete.")
    else:
        print("\nOffline assessment complete. AI failed.")

    return exit_code


def main():
    """Parse command-line arguments and select a workflow."""

    parser = argparse.ArgumentParser(
        description="Genomaniac bioinformatics assistant"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"{PROJECT_NAME} {VERSION}"
    )

    parser.add_argument(
        "--fastqc",
        metavar="REPORT",
        help="Path to a FastQC ZIP report"
    )

    parser.add_argument(
        "--ai",
        action="store_true",
        help="Enable AI-assisted FastQC interpretation"
    )

    parser.add_argument(
        "--output",
        metavar="DIRECTORY",
        help="Directory for generated QC reports"
    )

    args = parser.parse_args()

    # Validate argument combinations
    if args.ai and not args.fastqc:
        parser.error("--ai requires --fastqc")

    if args.output and not args.fastqc:
        parser.error("--output requires --fastqc")

    # Run FastQC analysis
    if args.fastqc:

        return fastqc_mode(
            zip_path=args.fastqc,
            use_ai=args.ai,
            output_dir=args.output
        )

    # Run interactive chat by default
    return chat_mode()


if __name__ == "__main__":
    sys.exit(main())

