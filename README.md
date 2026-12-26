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

## Token usage benchmark

The benchmark sends real Gemini requests through the repository-understanding,
bug-detection, root-cause, and patch-generation agents using the same fixed
sample repository on every run. It records Gemini's reported input, output,
and total token counts per request and stage. **Each run makes four billable
Gemini API calls.** Set `GEMINI_API_KEY` and `GEMINI_MODEL` before running it.

Create a baseline before making prompt or context changes:

```powershell
python -m app.benchmarks.token_usage --runs 1 --output benchmarks\baseline.json
```

After a code change, run the same benchmark and compare against that baseline:

```powershell
python -m app.benchmarks.token_usage --runs 1 --compare benchmarks\baseline.json
```

Use more runs to reduce the effect of varying model responses:

```powershell
python -m app.benchmarks.token_usage --runs 3 --compare benchmarks\baseline.json
```

The report shows average tokens per request for each agent and average total
tokens per run. Save a new `--output` report after reviewing a change to make
it the next comparison baseline. Compare results using the same Gemini model;
response-token counts can vary because model outputs are not deterministic.
