# acd-agents

An AI-assisted functional bug investigation service built with FastAPI,
LangGraph, and Gemini. It summarizes a repository, detects functional bugs,
analyzes root causes, proposes small changes, and validates patches in a
Docker sandbox.

## Configuration

Set `GEMINI_API_KEY` and `GEMINI_MODEL` in the environment (or in a local
`.env` file). `GEMINI_MAX_OUTPUT_TOKENS` optionally sets a positive per-call
Gemini output limit; it defaults to `4096`.

Repository prompts use bounded source excerpts and compact metadata. Patch
generation returns only the exact code block to replace and its replacement;
the service builds the unified diff locally. Root-cause and patch requests for
multiple findings run with a concurrency limit of four.

## Development

Install dependencies with `pip install -r requirements.txt`, then run
`python -m pytest`.
