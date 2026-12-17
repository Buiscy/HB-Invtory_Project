import asyncio
import logging
import sys
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

# Let Python find the ai_service package when this file is run directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_service.agent import answer_question  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

app = Flask(__name__)
MAX_QUESTION_LENGTH = 1000

# Allow the Client Web Interface (served by Web-services/run.sh) to call this API
CORS(app, origins=["http://127.0.0.1:3000", "http://localhost:3000"])


@app.route("/health", methods=["GET"])
def health():
    """Check that the AI Query Service is running."""
    return jsonify({"status": "ok"})


@app.route("/api/v1/query", methods=["POST"])
def query():
    """Receive a user question and return a grounded answer.

    Request body:  {"question": "..."}
    Response body: {"answer": "...", "tool_calls": [...], "usage": {...}}
    """
    data = request.get_json(silent=True)
    question = data.get("question") if isinstance(data, dict) else None

    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "error": "invalid_input",
            "message": "Send a JSON body with a non-empty 'question' string.",
        }), 400

    question = question.strip()
    if len(question) > MAX_QUESTION_LENGTH:
        return jsonify({
            "error": "invalid_input",
            "message": f"The question must be at most {MAX_QUESTION_LENGTH} characters.",
        }), 400

    result = asyncio.run(answer_question(question))

    # 503 if Claude itself was unreachable; otherwise 200, even for
    # "not found" answers, because the service did its job and replied
    status = 503 if result.get("error") == "ai_unavailable" else 200
    return jsonify(result), status


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002)
