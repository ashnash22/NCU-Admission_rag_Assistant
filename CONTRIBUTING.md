# Contributing to NCU Admission Intelligence Assistant

Thank you for your interest in contributing to the **NCU Admission Intelligence Assistant**! This project maintains strict standards for factual grounding, source traceability, security, and automated verification.

## Development Workflow

1. **Fork & Branch:**
   - Fork the repository and create a descriptive branch from `main` (e.g., `feat/hybrid-reranker`, `fix/citation-parser`).
2. **Environment Setup:**
   ```bash
   python -m venv .venv
   # Activate virtual environment, then install dependencies:
   pip install -r requirements.txt
   cp .env.example .env
   ```
3. **Frontend Development (Optional):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. **Code Quality & Grounding Standards:**
   - Never hardcode API keys, credentials, or confidential university documents.
   - Never fabricate citations, chunk IDs, or benchmark metrics.
   - All RAG answers must remain grounded exclusively in retrieved policy evidence with verifiable source citations.
   - Preserve existing docstrings and update relevant documentation in `docs/` when changing architecture or endpoints.
5. **Testing Before Opening a PR:**
   - Run the unit test suite:
     ```bash
     pytest -v -m "not integration" tests/task5 tests/test_preprocessing.py tests/test_html_and_tables.py
     ```
   - Type-check and build the frontend if modified:
     ```bash
     cd frontend && npm run build
     ```
6. **Pull Request Guidelines:**
   - Use the provided `.github/PULL_REQUEST_TEMPLATE.md`.
   - Include a clear summary of changes, linked issues, and actual test output.
