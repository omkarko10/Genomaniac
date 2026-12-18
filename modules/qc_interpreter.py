
from pathlib import Path

from modules.prompt_builder import build_qc_prompt
from modules.llm_client import generate_response


def interpret_fastqc(zip_path):
    """Generate an AI-assisted interpretation of FastQC results."""

    zip_path = Path(zip_path)

    # Validate the input file
    if not zip_path.is_file():
        raise FileNotFoundError(
            f"FastQC report not found: {zip_path}"
        )

    # Generate the evidence-based prompt
    prompt = build_qc_prompt(zip_path)

    # Send the prompt to Gemini
    result = generate_response(prompt)

    # Return the interpretation and metadata
    return {
        "source": zip_path.name,
        "provider": result["provider"],
        "model": result["model"],
        "interpretation": result["response"],
        "token_usage": {
            "input": result["input_tokens"],
            "output": result["output_tokens"],
            "total": result["total_tokens"]
        }
    }
