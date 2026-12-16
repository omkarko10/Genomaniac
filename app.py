
import sys

from modules.llm_client import generate_response

PROJECT_NAME = "Genomaniac"
VERSION = "0.0.2"


def display_banner():
    print("=" * 55)
    print(f"{PROJECT_NAME} | Version {VERSION}")
    print("AI-powered Bioinformatics Assistant")
    print("=" * 55)

    print("Python version:", sys.version.split()[0])
    print("Phase 1: FastQC AI Interpreter")
    print("Status: Gemini integration enabled")

    print("\nType your bioinformatics question.")
    print("Type 'exit' or 'quit' to close the application.")
    print("=" * 55)


def main():

    display_banner()

    while True:

        try:
            prompt = input("\nGenomaniac > ").strip()

            if prompt.lower() in ("exit", "quit"):
                print("Thank you for using Genomaniac!")
                break

            if not prompt:
                print("Please enter a valid question.")
                continue

            print("\nGenerating AI response...\n")

            result = generate_response(prompt)

            print("AI Response:")
            print(result["response"])

            print("\n" + "-" * 55)

            print("Provider:", result["provider"])
            print("Model:", result["model"])
            print("Input tokens:", result["input_tokens"])
            print("Output tokens:", result["output_tokens"])
            print("Total tokens:", result["total_tokens"])

            print("-" * 55)

        except (ValueError, RuntimeError) as error:
            print(f"\nError: {error}")

        except (KeyboardInterrupt, EOFError):
            print("\nGenomaniac closed.")
            break


if __name__ == "__main__":
    main()

