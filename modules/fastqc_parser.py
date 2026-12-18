
import zipfile
from pathlib import Path


def parse_fastqc(zip_path):
    """Extract summary and basic statistics from a FastQC ZIP."""

    zip_path = Path(zip_path)

    if not zip_path.is_file():
        raise FileNotFoundError(
            f"FastQC file not found: {zip_path}"
        )

    if not zipfile.is_zipfile(zip_path):
        raise ValueError("Invalid ZIP archive.")

    report = {
        "source": zip_path.name,
        "basic_statistics": {},
        "modules": {},
        "status_counts": {
            "PASS": 0,
            "WARN": 0,
            "FAIL": 0
        }
    }

    with zipfile.ZipFile(zip_path, "r") as archive:

        files = archive.namelist()

        # Locate required files
        summary_file = next(
            (name for name in files
             if name.endswith("/summary.txt")),
            None
        )

        data_file = next(
            (name for name in files
             if name.endswith("/fastqc_data.txt")),
            None
        )

        if not summary_file or not data_file:
            raise ValueError(
                "Required FastQC report files are missing."
            )

        # Parse module statuses
        summary = archive.read(summary_file).decode("utf-8")

        for line in summary.splitlines():

            if not line.strip():
                continue

            status, module, filename = line.split("\t", 2)

            status = status.upper()

            report["modules"][module] = status

            if status in report["status_counts"]:
                report["status_counts"][status] += 1

        # Parse basic statistics
        data = archive.read(data_file).decode("utf-8")

        inside_basic_stats = False

        for line in data.splitlines():

            if line.startswith(">>Basic Statistics"):
                inside_basic_stats = True
                continue

            if inside_basic_stats:

                if line.startswith(">>END_MODULE"):
                    break

                if line.startswith("#") or not line.strip():
                    continue

                if "\t" in line:
                    key, value = line.split("\t", 1)
                    report["basic_statistics"][key] = value

    return report
