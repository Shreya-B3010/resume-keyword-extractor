# Resume Keyword Extractor (NLP Project)

A web application that reads a resume (PDF, DOCX or text), extracts keywords and skills
with Natural Language Processing, and compares it with a job description.

## Live app
Try the deployed app at [Resume Keyword Extractor](https://resume-keyword-extractor-fsbfyudbkhnaxt4rfvblkf.streamlit.app/).
It is hosted on Streamlit Community Cloud; the first load after a period of inactivity
may take a little longer.

The source is in the [GitHub repository](https://github.com/Shreya-B3010/resume-keyword-extractor).
Pushing changes to `main` triggers a redeploy.

## Run for a presentation (Windows)
1. Install Python 3.9 or newer.
2. Double-click `run_presentation.bat`. On first launch it creates a private Python
   environment and installs the requirements; this needs an internet connection.
3. The app opens in your browser at `http://localhost:8501`. Keep the command window
   open while presenting; close it to stop the app.
4. Click **Load sample** in the sidebar, then **Analyze resume**.

You can also run it from a terminal with `pip install -r requirements.txt` followed by
`streamlit run streamlit_app.py`.

## Deploy your own copy
To host another copy independently of this deployment, deploy it to Streamlit Community
Cloud:
1. Upload the contents of this project folder to a GitHub repository. Do not include
   `.venv`; it is excluded by `.gitignore`.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/) and connect that repository.
3. Set the app's main file to `streamlit_app.py` and deploy. Streamlit installs the
   packages listed in `requirements.txt`.
4. Use the URL Streamlit provides for your presentation.

The app processes uploaded resumes in memory, but when hosted, resume text is sent to the
hosting service for analysis. Use the included sample files for a public presentation.

The original Flask API remains available with `python app.py` at http://127.0.0.1:5000.

Run the tests with `python -m unittest discover -s tests`.

## Features
- PDF / DOCX / TXT upload or pasted text
- Keyword ranking (TF-IDF + TextRank + RAKE)
- Skill detection by category
- Name, email, phone, LinkedIn, GitHub and education extraction
- Job description match score with missing skills and keywords
- Resume quality checklist
- CSV and JSON download

## NLP pipeline
    File -> text extraction -> cleaning -> sentence splitting -> tokenisation
         -> lemmatisation -> stop-word removal -> n-gram candidates
         -> TF-IDF / TextRank / RAKE -> combined ranking -> web page

| Step | Technique | File |
|---|---|---|
| Preprocessing | Regex tokeniser, stop words, rule-based lemmatiser | nlp/preprocess.py |
| Keywords | TF-IDF, TextRank (PageRank), RAKE | nlp/keywords.py |
| Information extraction | Regular expressions, heuristics, skill dictionary | nlp/entities.py |
| Job matching | Cosine similarity, skill and keyword coverage | nlp/matcher.py |
| Web | Flask, HTML, CSS, JavaScript | app.py, templates/, static/ |

## Formulas
- **TF-IDF**: (1 + log tf) x idf. Rare but repeated terms score high. IDF is computed
  against the small reference corpus in `data/background.txt` plus the resume.
- **TextRank**: S(i) = (1-d)/N + d x sum over neighbours j of [w(j,i) / sum_k w(j,k)] x S(j), d = 0.85
- **RAKE**: word score = degree / frequency; phrase score = sum of its word scores
- **Final keyword score** = 100 x (0.45 TF-IDF + 0.40 TextRank + 0.15 RAKE), each scaled to 0-1
- **Match score** = 0.6 skill coverage + 0.2 keyword coverage + 0.2 min(cosine / 0.5, 1).
  If the job description has no known skill: 0.5 keyword coverage + 0.5 similarity part.

## Viva questions
- **Why remove stop words?** Words like "the" and "and" are frequent but carry little meaning.
- **What is lemmatisation?** Reducing a word to its base form, e.g. "libraries" to "library".
- **Why three algorithms?** TF-IDF measures distinctiveness, TextRank measures centrality in
  the text, RAKE favours meaningful multi-word phrases.
- **Why cosine similarity?** It compares direction of two vectors, so document length matters less.

## Limitations
- English only; scanned (image) PDFs need OCR, which is not included.
- Only skills listed in `data/skills.json` are detected as skills (add your own there).
- The lemmatiser handles mainly plurals. Name detection is a heuristic.
- The weights and quality checklist are design choices, not validated against real hiring
  systems. The tool was tested on sample data, with no accuracy benchmark.

## Future scope
spaCy named entity recognition, BERT embeddings for semantic matching, OCR, ranking many resumes.
