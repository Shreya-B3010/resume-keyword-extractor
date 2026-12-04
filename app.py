"""Flask web server. Run:  python app.py   then open http://127.0.0.1:5000"""
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from nlp.analyzer import analyze
from nlp.reader import read_file

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/analyze")
def api_analyze():
    try:
        file = request.files.get("resume")
        if file and file.filename:
            text = read_file(file.filename, file.read())
        else:
            text = request.form.get("resume_text", "")
        if len(text.split()) < 10:
            return jsonify(error="Not enough text found. Upload a resume or paste at least 10 words. "
                                 "Scanned (image-only) PDFs are not supported."), 400
        top_n = min(max(request.form.get("top_n", 20, type=int), 5), 40)
        return jsonify(analyze(text, request.form.get("job_description", ""), top_n))
    except RequestEntityTooLarge:
        raise
    except ValueError as e:
        return jsonify(error=str(e)), 400
    except Exception:
        app.logger.exception("analysis failed")
        return jsonify(error="Could not read this file. It may be damaged or password protected."), 400


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="File is larger than 5 MB."), 413


if __name__ == "__main__":
    app.run(debug=False, port=5000)
