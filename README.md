# Genomaniac

Genomaniac is a Python-based bioinformatics assistant that
combines conventional sequencing quality assessment with
generative AI.

I started this project to explore how AI can help researchers
interpret bioinformatics tool outputs and troubleshoot
sequencing workflows.

## Live Demo

Try Genomaniac directly in your browser.

https://genomaniac.streamlit.app

Upload a FastQC ZIP report or explore the built-in
demo dataset without installing any software.

The demo dataset includes a pre-generated Gemini interpretation.

You can also upload your own FastQC ZIP report and generate an AI interpretation using your Gemini API key. Quality assessment and report downloads work without a key.

API keys are submitted to the application server for processing. Gemini usage is subject to your Google project's quota and billing settings.

For research and educational use only.
Do not upload confidential or patient-identifiable data.

## Features

- Parse FastQC ZIP reports.
- Extract sequencing statistics and module results.
- Analyse base quality, adapter content and duplication levels.
- Generate rule-based quality assessments.
- Interpret QC findings using Google Gemini.
- Run quality assessment without an internet connection.
- Export results in JSON and Markdown formats.
- Handle missing files and API failures.
- Test core functionality using automated unit tests.

## Workflow

FASTQ -> FastQC -> Report Parser -> Metric Extraction
      -> Quality Assessment -> Optional AI Interpretation
      -> JSON / Markdown Reports

## Requirements

- Linux or WSL
- Python 3.14.4 (tested version)
- FastQC for generating sequencing quality reports
- Gemini API key for optional AI interpretation

The core application uses Python's standard library.

## Installation

```bash
git clone https://github.com/omkarko10/Genomaniac.git
cd Genomaniac

python3 -m venv .venv
source .venv/bin/activate
```

For AI interpretation, create a local `.env` file:

```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.5-flash-lite
GEMINI_API_KEY=your_api_key
```

The `.env` file is excluded from version control.

## Usage

View available commands:

```bash
python app.py --help
```

Run offline quality assessment:

```bash
python app.py --fastqc sample_data/fastqc/demo_reads_fastqc.zip
```

Enable AI interpretation:

```bash
python app.py \
  --fastqc sample_data/fastqc/demo_reads_fastqc.zip \
  --ai
```

Export reports:

```bash
python app.py \
  --fastqc sample_data/fastqc/demo_reads_fastqc.zip \
  --ai \
  --output results/qc/
```

## Dataset Validation

The application was tested using a synthetic FASTQ dataset
and a publicly available Drosophila melanogaster RNA-seq
dataset (GSM461178).

| Metric | Synthetic | Drosophila |
|---|---:|---:|
| Total reads | 1,000 | 100,000 |
| Read length | 100 bp | 37 bp |
| Mean positional quality | 38.8 | 37.75 |
| GC content | 50% | 53% |
| Maximum adapter content | 30% | 0.055% |
| FastQC PASS | 7 | 9 |
| FastQC WARN | 1 | 2 |
| FastQC FAIL | 2 | 0 |

For the public dataset, all 11 FastQC module statuses agreed
with the original report. Eight quantitative and positional
metrics were also independently verified.

Public dataset:
https://zenodo.org/records/61771

## Testing

```bash
python -m unittest discover -s tests -v
```

## Limitations

- AI interpretations require human verification.
- Biological sample context is not currently supplied to the
  AI model.
- FastQC warnings do not necessarily indicate sample failure.
- Validation across additional sequencing platforms and
  datasets is needed.

## Roadmap

- [x] AI-assisted FastQC interpretation
- [ ] Automated NGS pipelines
- [ ] Variant analysis and annotation
- [ ] RAG-based knowledge integration
- [ ] Agentic AI workflow automation
- [ ] Interactive web dashboard


## License

MIT
