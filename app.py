import sys
from pathlib import Path

PROJECT_NAME = "GenoPilot AI"
VERSION = "0.0.1"


def main():
    print("=" * 50)
    print(f"{PROJECT_NAME} | Version {VERSION}")
    print("=" * 50)

    print("Python version:", sys.version.split()[0])
    print("Project directory:", Path(__file__).resolve().parent)

    print("\nEnvironment setup successful.")
    print("Phase 1: FastQC AI Interpreter")
    print("Status: Development initialized.")

    print("=" * 50)


if __name__ == "__main__":
    main()
