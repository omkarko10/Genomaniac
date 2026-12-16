# Genomaniac

A Python-based project exploring the use of generative AI in bioinformatics workflows.

I started this project to learn how LLMs can be integrated with existing bioinformatics tools, particularly for sequencing quality assessment and pipeline troubleshooting.

The project is currently under development.

## Current features

- Command-line interface for asking bioinformatics questions.
- Gemini REST API integration.
- Automatic loading of API credentials from a local `.env` file.
- Token usage tracking.
- Retry handling for temporary API failures using exponential backoff and jitter.
- Unit tests for API responses, input validation and retry behaviour.

## Setup

Clone the repository:

```bash
git clone https://github.com/omkarko10/Genomaniac.git
cd Genomaniac
```

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local configuration file:

```bash
cp .env.example .env
```

Add your Gemini API key to `.env` and check that the configured model is available to your account.

Run the application:

```bash
python app.py
```

## Testing

```bash
python -m unittest discover -s tests -v
```

The unit tests use mocked API responses, so they do not require live API access or consume Gemini tokens.

### Test results

![Unit test results](screenshots/unit_tests.png)


## Project structure

```text
Genomaniac/
├── app.py
├── modules/
│   ├── __init__.py
│   └── llm_client.py
├── tests/
│   └── test_llm_client.py
├── requirements.txt
├── .env.example
└── README.md
```

## Development roadmap

- [x] Project and environment setup
- [x] Gemini API integration
- [x] Reusable LLM client
- [x] Command-line interface
- [x] Initial unit tests
- [ ] FastQC report parser
- [ ] AI-assisted FastQC interpretation
- [ ] Pipeline log analysis
- [ ] NGS workflow automation
- [ ] Agentic AI integration
- [ ] Dashboard
- [ ] Nextflow and Docker integration

## Limitations

The current version provides AI-generated answers to text prompts. It does not yet process sequencing files or FastQC reports.

Model availability depends on the API provider, and AI-generated biological explanations require verification.

This is a learning and research project, not a clinical diagnostic tool.

## Development environment

Python 3.14.4, Ubuntu (WSL), Git and Gemini REST API.

## Author

Omkar Revankar

MSc Biotechnology and Bioinformatics, IBAB

## License

MIT
