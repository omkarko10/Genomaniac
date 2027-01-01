
from pathlib import Path

from modules.prompt_builder import build_qc_prompt
from modules.llm_client import generate_response


def interpret_fastqc(zip_path):
    """Use the local CLI configuration."""
    return _interpret_fastqc(zip_path, generate_response)


def interpret_fastqc_with_key(zip_path, *, api_key, model):
    """Use only the visitor's key for this report."""
    from functools import partial
    from modules.llm_client import generate_response_with_key

    generate = partial(generate_response_with_key, api_key=api_key, model=model)
    return _interpret_fastqc(zip_path, generate)


def _interpret_fastqc(zip_path, generate):
    """Build the prompt and format the result for either caller."""
    zip_path = Path(zip_path)

    # Validate the input file
    if not zip_path.is_file():
        raise FileNotFoundError(
            f"FastQC report not found: {zip_path}"
        )

    # Generate the evidence-based prompt
    prompt = build_qc_prompt(zip_path)

    # Send the prompt to Gemini
    result = generate(prompt)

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
