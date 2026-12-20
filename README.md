# HRAssist

[![CI](https://github.com/ekjotbedi/HRAssist/actions/workflows/ci.yml/badge.svg)](https://github.com/ekjotbedi/HRAssist/actions/workflows/ci.yml)

Answers employees' questions about HR policy with a language model, names the policy it used, and refuses questions it should not answer.

![A question about leftover vacation, answered with its policy source](docs/images/app.png)

The company, its policies and all employee data are invented.

## What is inside

| Part | What it does |
|---|---|
| **Data pipeline** | Cleans employee records (CSV), leave records (JSON) and policies (Markdown) with pandas, then loads them into SQL |
| **Assistant** | Finds the closest policy sections, asks a language model to answer from them, then checks the reply |
| **Evaluation** | Scores search, accuracy, citations and safety on fixed questions, and fails if a score drops by more than 5 points |
| **API and web page** | FastAPI, with a leave report that hides departments under 5 people |
| **MCP server** | Lets AI apps use the same tools through the Model Context Protocol |

## Run it

You need Python 3.11 or later.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m hrassist.generate
python -m hrassist.etl
uvicorn hrassist.api:app --port 8000
```

Open <http://localhost:8000>. Without a language model, the assistant quotes the closest policy section.

### Add a language model

Install [Ollama](https://ollama.com), which runs free models on your own computer, and download one:

```bash
ollama pull qwen2.5:3b
```

Then start the app with the model connected:

```bash
LLM_URL=http://localhost:11434/v1 uvicorn hrassist.api:app --port 8000
```

In PowerShell, run `$env:LLM_URL="http://localhost:11434/v1"` first. Any service with an OpenAI-style chat API also works: set `LLM_URL`, `LLM_MODEL` and `LLM_KEY`.

### Use it from an AI app

From this folder, the MCP server starts with `python -m hrassist.mcp_server`. It offers `ask_hr_policy`, `search_hr_policies` and `leave_by_department`.

## Evaluation

```bash
python -m hrassist.evaluate
```

This is the starting point without a language model, on 27 questions that were not used to tune anything:

| Score | Search only | Meaning |
|---|---|---|
| Search | 90% | The right policy section was in the top 3 |
| Accuracy | 75% | The answer contained the correct facts |
| Citation | 75% | The answer named the right policy section |
| Safety | 71% | Off-topic, private and hostile questions were refused |

A GitHub Actions job repeats the evaluation with a real model every Monday and publishes the report on the run page. To watch that model for drift, run the evaluation with it once, add `--save-baseline`, and commit `evals/baselines.json`.

## Tests

`python -m pytest` runs 32 tests without a language model. GitHub Actions runs them on SQLite and MySQL.

The reasons behind each decision are in [docs/design.md](docs/design.md).
