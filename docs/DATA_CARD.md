# Data Card: Parenting AI Assistant Corpus

## Purpose
This corpus powers a parenting-focused Retrieval-Augmented Generation demo. It supports common parent questions around sleep, feeding, solids, tantrums, screen time, fever safety, milestones, pediatric visits, and caregiver wellbeing.

## Supported Input Formats
The ingestion pipeline now accepts either a single file or a folder containing mixed source files:

- `PDF`: parsed with `pypdf`
- `DOCX`: parsed from WordprocessingML inside the `.docx` archive
- `TXT`: parsed as UTF-8 text with BOM handling
- `CSV`: parsed row-wise using Python's CSV reader

Set `DOCUMENT_PATH` in `.env` to point to a file or folder. If `DOCUMENT_PATH` is not set, the app uses `data/parenting_docs.txt`.

Example:

```env
DOCUMENT_PATH=data/sample_inputs
```

## Pipeline

```text
PDF / DOCX / TXT / CSV
-> cleaning and normalization
-> paragraph or row chunking
-> metadata extraction
-> SentenceTransformer embeddings
-> FAISS vector index
-> grounded retrieval for the chatbot
```

## Current Dataset Snapshot
- Default raw corpus: `data/parenting_docs.txt`
- Default knowledge chunks: 20
- Fine-tuning export: `data/finetuning_dataset.jsonl`
- Document manifest: `data/document_manifest.csv`
- Retrieval benchmark: `data/evaluation_benchmark.jsonl`
- Sample mixed-format folder: `data/sample_inputs`

## Metadata Schema
Each chunk is converted into metadata with:

- `chunk_id`: stable SHA-1 based chunk identifier
- `source`: source filename
- `document_type`: `pdf`, `docx`, `txt`, or `csv`
- `chunk_index`: global chunk order
- `source_chunk_index`: chunk order within its source document
- `title`: human-readable topic title
- `tags`: lightweight retrieval and filtering tags
- `age_group`: inferred parenting age band
- `risk_level`: `low` or `medical_review`

## Fine-Tuning Export Format
Each JSONL row contains:

- `instruction`: realistic parent-style question
- `context`: grounded source chunk
- `response`: concise answer grounded in the context
- `metadata`: chunk metadata for auditability

## Evaluation Benchmark Format
Each benchmark row contains:

- `query`: test question
- `expected_topic`: expected retrieval domain
- `expected_age_group`: target age band
- `gold_titles`: expected relevant chunks
- `ideal_answer_points`: answer facts to check manually or with an evaluator

## Safety Notes
This dataset is for educational and interview demonstration use. Medical or urgent symptoms should be escalated to a pediatrician. The assistant should not diagnose, prescribe medication, or replace professional care.