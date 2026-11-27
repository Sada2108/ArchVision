"""ArchVision AI - Flask backend.

Endpoints:
  GET  /                         - questionnaire UI
  GET  /result                   - results UI
  POST /api/brief                - submit & validate questionnaire brief
  POST /api/prompt               - generate image-generation prompt
  POST /api/reports              - generate PDF + DOCX reports
  GET  /download/<path:filename> - download a generated report
  GET  /image/<path:filename>    - serve a generated image
"""

from __future__ import annotations

import os
import uuid
from typing import Any, Dict

from flask import Flask, request, jsonify, render_template, send_from_directory, session

from config import (
    BASE_DIR,
    SECRET_KEY,
    DEBUG,
    GENERATED_IMAGES_DIR,
    GENERATED_REPORTS_DIR,
)
from generators.prompt_generator import generate_prompt
from generators.document_generator import DocumentGenerator
from services.image_service import ImageService

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = SECRET_KEY

image_service = ImageService()
doc_generator = DocumentGenerator()

# In-memory store for the latest brief per session (MVP simplicity).
# In production, replace with a database + signed short-lived tokens.
_brief_store: Dict[str, Dict[str, Any]] = {}


def _safe_filename(filename: str) -> str:
    base = os.path.basename(filename)
    safe = "".join(c for c in base if c.isalnum() or c in ("-", "_", "."))
    if not safe:
        safe = "file"
    return safe


def _store_brief(brief: Dict[str, Any]) -> str:
    key = str(uuid.uuid4())
    _brief_store[key] = brief
    session["brief_key"] = key
    return key


def _get_brief() -> Dict[str, Any]:
    key = session.get("brief_key")
    if not key or key not in _brief_store:
        return {}
    return _brief_store[key]


# --------------------------------------------------------------------------- #
# Pages
# --------------------------------------------------------------------------- #
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/result")
def result():
    return render_template("result.html")


# --------------------------------------------------------------------------- #
# API
# --------------------------------------------------------------------------- #
@app.route("/api/brief", methods=["POST"])
def submit_brief():
    """Receive and validate the questionnaire brief. Returns the structured JSON."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON payload"}), 400

    # Light validation: ensure required top-level sections exist (allow empty dicts).
    required_sections = ["site", "building", "kitchen_living", "architecture", "windows", "construction"]
    missing = [s for s in required_sections if s not in data]
    if missing:
        return jsonify({"error": f"Missing sections: {', '.join(missing)}"}), 400

    # Sanitize strings recursively (no code execution of user content).
    brief = _sanitize_brief(data)
    brief["id"] = str(uuid.uuid4())
    brief["created_at"] = __import__("datetime").datetime.now().isoformat()

    key = _store_brief(brief)
    return jsonify({"status": "ok", "brief_id": brief["id"], "store_key": key, "brief": brief}), 200


@app.route("/api/brief", methods=["GET"])
def get_brief():
    """Retrieve the stored brief for the current session."""
    brief = _get_brief()
    if not brief:
        return jsonify({"error": "No brief available"}), 404
    return jsonify({"status": "ok", "brief": brief}), 200


@app.route("/api/prompt", methods=["POST"])
def generate_prompt_endpoint():
    """Generate an image-generation prompt from the stored brief."""
    data = request.get_json(silent=True) or {}
    brief = data.get("brief") or _get_brief()
    if not brief:
        return jsonify({"error": "No brief available. Submit the questionnaire first."}), 400

    prompt = generate_prompt(brief)
    return jsonify({"status": "ok", "prompt": prompt}), 200


@app.route("/api/reports", methods=["POST"])
def generate_reports():
    """Generate PDF and DOCX reports from the stored brief."""
    data = request.get_json(silent=True) or {}
    brief = data.get("brief") or _get_brief()
    if not brief:
        return jsonify({"error": "No brief available. Submit the questionnaire first."}), 400

    prompt = data.get("prompt") or generate_prompt(brief)

    # Attempt image generation (honest demo state if no provider).
    image_result = image_service.generate(prompt, f"concept_{brief.get('id','')}.png")

    pdf_path = doc_generator.generate_pdf(brief, prompt, image_path=image_result.image_path)
    docx_path = doc_generator.generate_docx(brief, prompt, image_path=image_result.image_path)

    return jsonify({
        "status": "ok",
        "pdf": os.path.basename(pdf_path),
        "docx": os.path.basename(docx_path),
        "image": {
            "generated": image_result.success,
            "demo": image_result.demo,
            "message": image_result.message,
            "filename": os.path.basename(image_result.image_path) if image_result.image_path else None,
        },
        "prompt": prompt,
    }), 200


@app.route("/download/<path:filename>")
def download_report(filename):
    safe = _safe_filename(filename)
    return send_from_directory(GENERATED_REPORTS_DIR, safe, as_attachment=True)


@app.route("/api/generate-image", methods=["POST"])
def generate_image():
    """Generate an architectural concept image from the stored brief."""
    data = request.get_json(silent=True) or {}
    brief = data.get("brief") or _get_brief()
    if not brief:
        return jsonify({"error": "No brief available. Submit the questionnaire first."}), 400

    prompt = data.get("prompt") or generate_prompt(brief)

    image_result = image_service.generate(prompt, f"concept_{brief.get('id','')}.png")

    return jsonify({
        "status": "ok" if image_result.success else "error",
        "image": {
            "generated": image_result.success,
            "demo": image_result.demo,
            "message": image_result.message,
            "filename": os.path.basename(image_result.image_path) if image_result.image_path else None,
        },
        "prompt": prompt,
    }), 200 if image_result.success else 400


@app.route("/image/<path:filename>")
def serve_image(filename):
    safe = _safe_filename(filename)
    return send_from_directory(GENERATED_IMAGES_DIR, safe, as_attachment=False)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _sanitize_brief(obj):
    """Recursively sanitize strings in the brief to avoid unsafe content."""
    if isinstance(obj, dict):
        return {k: _sanitize_brief(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_brief(v) for v in obj]
    if isinstance(obj, str):
        # Strip dangerous script-ish patterns; keep everything else as data.
        return obj.replace("<script", "").replace("</script>", "").strip()
    return obj


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=DEBUG)
