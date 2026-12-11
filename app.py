


from pathlib import Path
from datetime import datetime
from io import BytesIO
import json
import re
import sqlite3

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_file,
    url_for
)

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from xml.sax.saxutils import escape


# --------------------------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "resumeai_history.db"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# --------------------------------------------------
# 2. SKILLS DATABASE
# --------------------------------------------------

SKILL_ALIASES = {
    "Python": ["python"],
    "Java": ["java"],
    "C++": ["c++"],
    "C": ["c"],
    "JavaScript": ["javascript", "js"],
    "HTML": ["html"],
    "CSS": ["css"],
    "Bootstrap": ["bootstrap"],
    "React": ["react", "react.js"],
    "SQL": ["sql"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MongoDB": ["mongodb"],
    "Flask": ["flask"],
    "Django": ["django"],
    "Streamlit": ["streamlit"],
    "Machine Learning": ["machine learning"],
    "Artificial Intelligence": ["artificial intelligence"],
    "Data Analysis": ["data analysis"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "Git": ["git"],
    "GitHub": ["github"],
    "REST API": ["rest api", "restful api"],
    "Excel": ["excel", "microsoft excel"],
    "Power BI": ["power bi"],
    "Tableau": ["tableau"],
    "OOP": ["oop", "object-oriented programming",
            "object oriented programming"],
    "Data Structures": ["data structures"],
    "Algorithms": ["algorithms"],
    "Linux": ["linux"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "Docker": ["docker"],
    "Communication": ["communication skills", "communication"],
    "Problem Solving": ["problem solving", "problem-solving"]
}


# --------------------------------------------------
# 3. DATABASE SETUP
# --------------------------------------------------

def get_database_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_database_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                job_title TEXT NOT NULL,
                match_score INTEGER NOT NULL,
                matched_skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                resume_skills TEXT NOT NULL,
                suggestions TEXT NOT NULL,
                score_note TEXT NOT NULL
            )
        """)


initialize_database()


# --------------------------------------------------
# 4. SKILL DETECTION
# --------------------------------------------------

def detect_skills(text):
    detected = set()
    text = text.lower()

    for skill, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            pattern = (
                r"(?<!\w)"
                + re.escape(alias)
                + r"(?!\w)"
            )

            # Prevent C from matching the C in C++.
            if skill == "C":
                pattern = r"(?<!\w)c(?![\w+#])"

            if re.search(pattern, text):
                detected.add(skill)
                break

    return sorted(detected)


# --------------------------------------------------
# 5. EXTRACT TEXT FROM A PDF RESUME
# --------------------------------------------------

def extract_pdf_text(uploaded_file):
    uploaded_file.stream.seek(0)
    reader = PdfReader(uploaded_file.stream)

    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            raise ValueError(
                "This PDF is password-protected. "
                "Please upload an unlocked PDF."
            )

    page_text = []

    for page in reader.pages:
        page_text.append(page.extract_text() or "")

    text = "\n".join(page_text).strip()

    if not text:
        raise ValueError(
            "No readable text was found in this PDF. "
            "If it is a scanned document, use a text-based PDF."
        )

    return text


# --------------------------------------------------
# 6. GENERATE IMPROVEMENT SUGGESTIONS
# --------------------------------------------------

def generate_suggestions(missing_skills, matched_skills):
    suggestions = []

    for skill in missing_skills[:5]:
        suggestions.append(
            f"If you genuinely have {skill} experience, "
            f"add it to your resume with an example project "
            f"or a measurable result."
        )

    if not matched_skills:
        suggestions.append(
            "Review the job requirements and clearly describe "
            "your relevant skills and projects."
        )

    suggestions.append(
        "Add measurable achievements to your projects where "
        "possible, such as time saved or data processed."
    )

    suggestions.append(
        "Tailor your career objective or summary to the "
        "specific job you are applying for."
    )

    suggestions.append(
        "Keep your resume readable, accurate, and focused "
        "on skills relevant to the role."
    )

    return suggestions[:7]


# --------------------------------------------------
# 7. SAVE ANALYSIS TO DATABASE
# --------------------------------------------------

def save_analysis(
    job_title,
    match_score,
    matched_skills,
    missing_skills,
    resume_skills,
    suggestions,
    score_note
):
    current_date = datetime.now().strftime("%Y-%m-%d %H:%M")

    with get_database_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO analyses (
                date,
                job_title,
                match_score,
                matched_skills,
                missing_skills,
                resume_skills,
                suggestions,
                score_note
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            current_date,
            job_title,
            match_score,
            json.dumps(matched_skills),
            json.dumps(missing_skills),
            json.dumps(resume_skills),
            json.dumps(suggestions),
            score_note
        ))

        return cursor.lastrowid


def get_analysis(analysis_id):
    with get_database_connection() as connection:
        return connection.execute(
            "SELECT * FROM analyses WHERE id = ?",
            (analysis_id,)
        ).fetchone()


def decode_analysis(row):
    return {
        "id": row["id"],
        "date": row["date"],
        "job_title": row["job_title"],
        "match_score": row["match_score"],
        "matched_skills": json.loads(row["matched_skills"]),
        "missing_skills": json.loads(row["missing_skills"]),
        "resume_skills": json.loads(row["resume_skills"]),
        "suggestions": json.loads(row["suggestions"]),
        "score_note": row["score_note"]
    }


# --------------------------------------------------
# 8. HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------------------------
# 9. ANALYZE RESUME
# --------------------------------------------------

@app.route("/analyze", methods=["POST"])
def analyze_resume():
    uploaded_file = request.files.get("resume")
    job_description = request.form.get(
        "jobDescription", ""
    ).strip()

    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({
            "error": "Please upload your resume PDF."
        }), 400

    if not uploaded_file.filename.lower().endswith(".pdf"):
        return jsonify({
            "error": "Only PDF resumes are supported."
        }), 400

    if not job_description:
        return jsonify({
            "error": "Please enter the job description."
        }), 400

    try:
        resume_text = extract_pdf_text(uploaded_file)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception:
        return jsonify({
            "error": "The PDF could not be read. "
                     "Please upload a valid, readable PDF."
        }), 400

    resume_skills = detect_skills(resume_text)
    job_skills = detect_skills(job_description)

    if not job_skills:
        return jsonify({
            "error": "I couldn't identify supported skills "
                     "in the job description. Try including "
                     "specific skills such as Python, SQL, "
                     "HTML, or communication."
        }), 400

    matched_skills = sorted(
        set(resume_skills) & set(job_skills)
    )

    missing_skills = sorted(
        set(job_skills) - set(resume_skills)
    )

    match_score = round(
        len(matched_skills) / len(job_skills) * 100
    )

    score_note = (
        "This score is the percentage of detected job-description "
        "skills also found in your resume. It is a keyword-based "
        "comparison, not a prediction of hiring success."
    )

    first_line = next(
        (
            line.strip()
            for line in job_description.splitlines()
            if line.strip()
        ),
        "Job analysis"
    )

    job_title = first_line[:80]

    suggestions = generate_suggestions(
        missing_skills,
        matched_skills
    )

    analysis_id = save_analysis(
        job_title,
        match_score,
        matched_skills,
        missing_skills,
        resume_skills,
        suggestions,
        score_note
    )

    return jsonify({
        "success": True,
        "id": analysis_id,
        "match_score": match_score,
        "score_note": score_note,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "resume_skills": resume_skills,
        "suggestions": suggestions,
        "report_url": url_for(
            "download_report",
            analysis_id=analysis_id
        )
    })


# --------------------------------------------------
# 10. ANALYSIS HISTORY
# --------------------------------------------------

@app.route("/history")
def history():
    with get_database_connection() as connection:
        rows = connection.execute("""
            SELECT id, date, job_title, match_score
            FROM analyses
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

    return jsonify({
        "history": [
            {
                "id": row["id"],
                "date": row["date"],
                "job_title": row["job_title"],
                "match_score": row["match_score"]
            }
            for row in rows
        ]
    })


# --------------------------------------------------
# 11. DOWNLOAD PDF REPORT
# --------------------------------------------------

@app.route("/report/<int:analysis_id>")
def download_report(analysis_id):
    row = get_analysis(analysis_id)

    if row is None:
        return jsonify({
            "error": "Analysis report not found."
        }), 404

    analysis = decode_analysis(row)

    pdf_buffer = BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(
        Paragraph("ResumeAI Analysis Report", styles["Title"])
    )
    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            f"<b>Job description:</b> "
            f"{escape(analysis['job_title'])}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"<b>Analysis date:</b> "
            f"{escape(analysis['date'])}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            f"Resume keyword match: {analysis['match_score']}%",
            styles["Heading2"]
        )
    )

    story.append(
        Paragraph(
            escape(analysis["score_note"]),
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 14))

    story.append(
        Paragraph("Matched Skills", styles["Heading2"])
    )

    matched = analysis["matched_skills"] or ["None detected"]

    story.append(
        Paragraph(
            escape(", ".join(matched)),
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Missing Job Skills", styles["Heading2"])
    )

    missing = analysis["missing_skills"] or ["None detected"]

    story.append(
        Paragraph(
            escape(", ".join(missing)),
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Skills Found in Resume", styles["Heading2"])
    )

    resume_skills = analysis["resume_skills"] or ["None detected"]

    story.append(
        Paragraph(
            escape(", ".join(resume_skills)),
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Improvement Suggestions", styles["Heading2"])
    )

    for suggestion in analysis["suggestions"]:
        story.append(
            Paragraph(
                "&#8226; " + escape(suggestion),
                styles["Normal"]
            )
        )
        story.append(Spacer(1, 5))

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "Note: This report uses keyword matching. "
            "It does not evaluate every aspect of a resume "
            "or guarantee employment.",
            styles["Italic"]
        )
    )

    document.build(story)

    pdf_buffer.seek(0)

    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=f"resumeai_report_{analysis_id}.pdf",
        mimetype="application/pdf"
    )


# --------------------------------------------------
# 12. FRIENDLY FILE-SIZE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "The uploaded request is too large. "
                 "Please use a PDF smaller than 5 MB."
    }), 413


# --------------------------------------------------
# 13. RUN THE APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    print("ResumeAI project folder:", BASE_DIR)
    print("Database location:", DATABASE_PATH)
    app.run(debug=True)
