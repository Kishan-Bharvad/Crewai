# CrewAI Medical Invoice Generator

This project uses CrewAI agents to generate a medical invoice from a PDF layout and patient billing data stored in Neo4j. It uses Google Gemini as the language model.

## How it works

The main workflow in `final.py` runs three agents sequentially:

1. Reads the layout of `medical-hospital-invoice-template.pdf` and creates an HTML template.
2. Queries Neo4j for patient and billing information.
3. Inserts the patient data into the generated HTML template.

## Requirements

- macOS, Linux, or Windows
- Python 3.10 to 3.13
- A Google Gemini API key
- A running Neo4j database
- `wkhtmltopdf` for scripts that convert HTML to PDF

## Local setup

Clone the repository and enter the project directory:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Crewai
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requriment.txt
```

## Environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

Update `.env` with your credentials:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GOOGLE_API_KEY=your_google_api_key
SERPER_API_KEY=your_serper_api_key
NEO4J_PASSWORD=your_neo4j_password
```

Never commit `.env` to Git. It is excluded by `.gitignore`.

## Start Neo4j with Docker

With Docker Desktop running, create a local Neo4j container:

```bash
docker run -d \
  --name crewai-neo4j \
  -p 7474:7474 \
  -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_neo4j_password \
  neo4j:5
```

The password in this command must match `NEO4J_PASSWORD` in `.env`. Neo4j Browser will be available at <http://localhost:7474>.

For later sessions, restart the existing container with:

```bash
docker start crewai-neo4j
```

## Run the project

Ensure Neo4j contains the patient and billing records expected by the queries, then run:

```bash
python final.py
```

## Main files

- `final.py` — main CrewAI invoice workflow
- `medical-hospital-invoice-template.pdf` — source invoice layout
- `sample_pdf.py` — PDF-generation experiment
- `file_working_html.py` — HTML-generation workflow
- `Stock/` — separate stock-analysis CrewAI example
- `.env.example` — environment-variable template
- `requriment.txt` — Python dependencies

## Privacy and security

The ignored output directories may contain medical, billing, or other private information. Review `git status` before every commit and do not commit credentials or patient data.

## Stop local services

Stop Neo4j:

```bash
docker stop crewai-neo4j
```

Leave the virtual environment:

```bash
deactivate
```
