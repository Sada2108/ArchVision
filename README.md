# ArchVision AI — MVP

AI-powered architectural concept generation application. Users complete a guided architectural questionnaire and the application converts their answers into a structured brief, an image-generation prompt, and downloadable PDF and DOCX design reports.

Built with **Python Flask** (backend) and **vanilla HTML/CSS/JavaScript** (frontend). No paid services or paid API keys required.

## Project structure

```
ArchVision-AI/
├── app.py                 # Flask backend + API endpoints
├── config.py              # Configuration (env-based)
├── requirements.txt       # Python dependencies
├── README.md
├── generators/
│   ├── prompt_generator.py   # brief -> image-generation prompt
│   └── document_generator.py # PDF (ReportLab) + DOCX (python-docx)
├── services/
│   └── image_service.py      # image provider adapter (placeholder/demo)
├── templates/
│   ├── index.html   # multi-step questionnaire
│   └── result.html  # report preview & downloads
├── static/
│   ├── css/style.css
│   └── js/app.js
├── static/images/      # placeholder for architectural imagery
├── generated/images/   # generated concept images (none by default)
└── generated/reports/  # generated PDF/DOCX reports
```

## Setup

1. Create a virtual environment (optional but recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python3 app.py
   ```

4. Open http://127.0.0.1:5000 in your browser.

## Configuration

`config.py` reads environment variables (via `python-dotenv`, `.env` if present):

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | `dev-secret-key-change-me` | Flask session secret |
| `FLASK_DEBUG` | `true` | Debug mode |
| `IMAGE_PROVIDER` | `none` | Image generation provider |
| `IMAGE_API_KEY` | (none) | Image provider API key |

No image provider is configured by default. The `image_service.py` adapter returns an honest demo/placeholder state ("No image generation provider is configured") instead of fabricating an image. To integrate a real provider, extend `ImageService._generate_with_provider` in `services/image_service.py`.

## API endpoints

| Endpoint | Method | Description |
|---|---|---|
| `GET /` | — | Questionnaire UI |
| `GET /result` | — | Report results UI |
| `POST /api/brief` | JSON | Submit & validate questionnaire brief |
| `POST /api/prompt` | JSON | Generate image-generation prompt from brief |
| `POST /api/reports` | JSON | Generate PDF + DOCX reports |
| `GET /download/<file>` | — | Download a generated report |
| `GET /image/<file>` | — | Serve a generated image |

## Design principles implemented

- Multi-step questionnaire (7 sections) with progress indicator, back/next controls, and per-step validation.
- Structured JSON project brief from questionnaire answers.
- Image-generation prompt built from user-provided design intent only.
- Honest image service: no fabricated images when no provider is connected.
- PDF and DOCX reports include: project overview, site analysis, room requirements, architectural concept, structural considerations, assumptions, missing/unknown information, concept image (if available), and engineering disclaimer.
- Separate download links for PDF and DOCX; files saved in `generated/reports/`.
- Filenames sanitized; user content never executed as code.
- API keys never exposed in frontend; no paid APIs required.

## Engineering disclaimer

Reports are AI-generated concept summaries based solely on user-provided responses. They are **not** structural engineering documents, architectural drawings, or construction specifications. No beam sizes, foundation depths, or load calculations are calculated or inferred. All engineering information must be verified by a licensed structural engineer, architect, and local building authority before construction.

## What works

- Full questionnaire flow with validation and navigation
- Brief submission, prompt generation, report generation (PDF + DOCX)
- File downloads
- Honest demo image state

## What remains incomplete (MVP scope)

- No real image generation provider connected (placeholder/demo state)
- Briefs stored in memory only (resets on server restart); use a database for persistence
- No user accounts or project history
- No .env file committed (create one if you want to set env vars)
