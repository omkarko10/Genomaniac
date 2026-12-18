
import zipfile
from pathlib import Path


def read_fastqc_modules(zip_path):
    """Read all sections from fastqc_data.txt."""

    zip_path = Path(zip_path)

    with zipfile.ZipFile(zip_path, "r") as archive:

        data_file = next(
            (
                name for name in archive.namelist()
                if name.endswith("/fastqc_data.txt")
            ),
            None
        )

        if data_file is None:
            raise ValueError("FastQC data file is missing.")

        data = archive.read(data_file).decode("utf-8")

    modules = {}
    current_module = None

    for line in data.splitlines():

        if line.startswith(">>END_MODULE"):
            current_module = None

        elif line.startswith(">>"):

            fields = line[2:].split("\t")

            current_module = fields[0]

            modules[current_module] = {
                "status": fields[1].upper()
                if len(fields) > 1 else None,
                "lines": []
            }

        elif current_module is not None:

            modules[current_module]["lines"].append(line)

    return modules


def extract_quality_metrics(modules):
    """Extract positional Phred quality measurements."""

    module = modules.get("Per base sequence quality")

    if not module:
        return None

    positions = []
    weighted_sum = 0
    total_positions = 0

    for line in module["lines"]:

        if line.startswith("#") or not line.strip():
            continue

        fields = line.split("\t")

        position = fields[0]
        mean_quality = float(fields[1])

        # FastQC may group positions into ranges
        if "-" in position:
            start, end = map(int, position.split("-"))
            width = end - start + 1
        else:
            width = 1

        positions.append({
            "position": position,
            "mean_quality": mean_quality
        })

        weighted_sum += mean_quality * width
        total_positions += width

    if not positions:
        return None

    lowest = min(
        positions,
        key=lambda item: item["mean_quality"]
    )

    return {
        "status": module["status"],
        "mean_positional_quality": round(
            weighted_sum / total_positions, 2
        ),
        "minimum_mean_quality": lowest["mean_quality"],
        "lowest_quality_position": lowest["position"],
        "regions_below_q30": [
            item["position"]
            for item in positions
            if item["mean_quality"] < 30
        ],
        "quality_profile": positions
    }


def extract_adapter_metrics(modules):
    """Extract adapter percentages and positions."""

    module = modules.get("Adapter Content")

    if not module:
        return None

    adapter_names = []
    maximum = None

    for line in module["lines"]:

        if line.startswith("#Position"):

            adapter_names = line.split("\t")[1:]
            continue

        if line.startswith("#") or not line.strip():
            continue

        fields = line.split("\t")
        position = fields[0]

        for name, value in zip(
            adapter_names, fields[1:]
        ):

            percentage = float(value)

            if (
                maximum is None
                or percentage > maximum["percentage"]
            ):

                maximum = {
                    "adapter": name,
                    "position": position,
                    "percentage": percentage
                }

    return {
        "status": module["status"],
        "maximum_adapter_content": maximum
    }


def extract_duplication_metrics(modules):
    """Extract FastQC estimated duplication levels."""

    module = modules.get("Sequence Duplication Levels")

    if not module:
        return None

    for line in module["lines"]:

        if line.startswith(
            "#Total Deduplicated Percentage"
        ):

            percentage = float(
                line.split("\t")[1]
            )

            return {
                "status": module["status"],
                "deduplicated_percentage": percentage,
                "estimated_duplication_percentage": round(
                    100 - percentage, 2
                )
            }

    return None


def extract_advanced_metrics(zip_path):
    """Return quantitative FastQC metrics."""

    modules = read_fastqc_modules(zip_path)

    return {
        "quality": extract_quality_metrics(modules),
        "adapters": extract_adapter_metrics(modules),
        "duplication": extract_duplication_metrics(modules)
    }
