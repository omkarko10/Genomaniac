
import random
from pathlib import Path

random.seed(42)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

output = PROJECT_ROOT / "sample_data/fastq/demo_reads.fastq"

output.parent.mkdir(parents=True, exist_ok=True)

READ_LENGTH = 100
TOTAL_READS = 1000

adapter = "AGATCGGAAGAGCACACGTCTGAACTCCAGTCA"

with output.open("w") as file:

    for i in range(TOTAL_READS):

        sequence = "".join(
            random.choices("ACGT", k=READ_LENGTH)
        )

        quality = "I" * READ_LENGTH

        # Add adapter contamination
        if i % 10 < 3:
            sequence = (
                sequence[:READ_LENGTH - len(adapter)]
                + adapter
            )

        # Add low-quality terminal bases
        if i % 5 == 0:
            quality = "I" * 80 + "+" * 20

        # Validate sequence and quality lengths
        if len(sequence) != len(quality):
            raise ValueError(
                f"Length mismatch in read {i + 1}"
            )

        file.write(
            f"@read_{i + 1}\n"
            f"{sequence}\n"
            f"+\n"
            f"{quality}\n"
        )

print("FASTQ generated:", output)
print("Total reads:", TOTAL_READS)
print("Read length:", READ_LENGTH)
print("Dataset generation complete.")
