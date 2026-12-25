import streamlit as st
from google import genai
from pypdf import PdfReader
from io import BytesIO
import os
import json
import re
import time

# ==========================================
# 1. CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Study Assistant",
    page_icon="📚",
    layout="centered"
)

try:
    API_KEY = st.secrets.get("GEMINI_API_KEY")
except Exception:
    API_KEY = None

API_KEY = API_KEY or os.getenv("GEMINI_API_KEY")

if not API_KEY:
    st.error("Gemini API key not found. Configure your API key first.")
    st.stop()

client = genai.Client(api_key=API_KEY)

MODEL_NAMES = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash-lite"]

# ==========================================
# 2. SESSION STATE
# ==========================================

if "result" not in st.session_state:
    st.session_state.result = ""

if "heading" not in st.session_state:
    st.session_state.heading = ""

if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = []

if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False

# ==========================================
# 3. CUSTOM FRONTEND DESIGN
# ==========================================

st.markdown("""
<style>
.main-title {
    text-align: center;
    font-size: 35px;
    font-weight: 800;
    color: #2563eb;
    margin-bottom: 5px;
}
.subtitle {
    text-align: center;
    color: #64748b;
    font-size: 13px;
    margin-bottom: 25px;
    letter-spacing: 2px;
}
.section-title {
    font-size: 20px;
    font-weight: 700;
    margin-top: 20px;
    margin-bottom: 12px;
}
div.stButton > button {
    width: 100%;
    min-height: 55px;
    border-radius: 10px;
    font-weight: 600;
    transition: 0.3s;
}
div.stButton > button:hover {
    border: 1px solid #2563eb;
    color: #2563eb;
}
.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 12px;
    margin-top: 35px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 4. APPLICATION HEADER
# ==========================================

st.markdown('<div class="main-title">📚 AI Study Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">LEARN SMARTER. STUDY BETTER.</div>', unsafe_allow_html=True)
st.write("Your personal AI learning assistant. Understand topics, summarize lecture notes and test your knowledge.")
st.divider()

# ==========================================
# 5. STUDENT INPUT
# ==========================================

st.markdown('<div class="section-title">📖 Your Study Material</div>', unsafe_allow_html=True)

user_text = st.text_area(
    "Enter a topic or paste your lecture notes:",
    height=200,
    placeholder="Example: Photosynthesis OR paste your full lecture notes here..."
)

st.markdown("**Or upload your lecture notes (PDF):**")

uploaded_pdf = st.file_uploader(
    "Choose a PDF document",
    type=["pdf"],
    help="Upload your lecture notes in PDF format."
)

pdf_text = ""

# ==========================================
# 6. PDF TEXT EXTRACTION
# ==========================================

if uploaded_pdf is not None:
    try:
        if uploaded_pdf.size > 20 * 1024 * 1024:
            st.error("PDF is too large. Please upload a PDF below 20MB.")
        else:
            reader = PdfReader(BytesIO(uploaded_pdf.getvalue()))
            for page in reader.pages:
                pdf_text += (page.extract_text() or "") + "\n"

            if pdf_text.strip():
                st.success(f"PDF uploaded successfully! {len(reader.pages)} page(s) detected.")
            else:
                st.warning("No readable text was found. This may be a scanned PDF.")
    except Exception as e:
        st.error(f"Could not read PDF: {e}")

final_input = user_text.strip()

if pdf_text.strip():
    final_input += "\n\nPDF LECTURE NOTES:\n" + pdf_text

st.divider()

# ==========================================
# 7. GEMINI AI FUNCTION
# ==========================================

def ask_ai(prompt):
    last_error = None
    with st.spinner("AI is processing your study material..."):
        for attempt in range(3):
            for model_name in MODEL_NAMES:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt
                    )
                    if response.text:
                        return response.text
                except Exception as e:
                    last_error = e
                    continue
            time.sleep(3)
    st.error(f"Gemini API Error: {last_error}")
    return None

# ==========================================
# 8. STUDY ACTIVITIES
# ==========================================

st.markdown('<div class="section-title">🎯 Choose Your Study Activity</div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:
    explain_btn = st.button("📘 Explain Topics", use_container_width=True)

with col2:
    summarize_btn = st.button("📝 Summarize Notes", use_container_width=True)

with col3:
    quiz_btn = st.button("📋 Generate Quiz", use_container_width=True)

# ==========================================
# 9. PROCESS STUDENT REQUEST
# ==========================================

if explain_btn or summarize_btn or quiz_btn:

    if not final_input:
        st.warning("Please enter a topic, paste your notes or upload a PDF first.")

    elif explain_btn:
        prompt = f"""
        Explain the following topic in simple language suitable for a beginner student.
        Instructions:
        - Use short paragraphs.
        - Explain important terms.
        - Give one real-life example.
        - Use clear and simple English.
        - Organize the explanation with headings.

        Topic:
        {final_input}
        """
        result = ask_ai(prompt)
        if result:
            st.session_state.result = result
            st.session_state.heading = "📘 Simple Explanation"
            st.session_state.quiz_questions = []
            st.session_state.quiz_submitted = False

    elif summarize_btn:
        prompt = f"""
        Summarize the following lecture notes into clear bullet points containing only the key ideas.
        Instructions:
        - Include important definitions.
        - Preserve important formulas and facts.
        - Use simple English.
        - Organize the summary with headings.
        - Do not remove important academic information.

        Lecture Notes:
        {final_input}
        """
        result = ask_ai(prompt)
        if result:
            st.session_state.result = result
            st.session_state.heading = "📝 Lecture Notes Summary"
            st.session_state.quiz_questions = []
            st.session_state.quiz_submitted = False

    elif quiz_btn:
        prompt = f"""
        Generate exactly 5 multiple-choice questions from the following topic or lecture notes.
        Return ONLY valid JSON. No markdown. No text before or after the JSON.
        Use this exact format:
        [
          {{"question": "Question text?", "options": ["A. Option 1", "B. Option 2", "C. Option 3", "D. Option 4"], "correct_answer": "A", "explanation": "Short explanation why the answer is correct"}}
        ]
        Requirements:
        - Exactly 5 questions
        - Each question must have 4 options labelled A, B, C, D
        - Only one option must be correct
        - Questions should test understanding

        Topic/Notes:
        {final_input}
        """
        result = ask_ai(prompt)
        if result:
            try:
                clean = re.sub(r"```json|```", "", result).strip()
                questions = json.loads(clean)
                st.session_state.quiz_questions = questions
                st.session_state.quiz_submitted = False
                st.session_state.result = ""
                st.session_state.heading = ""
                for i in range(10):
                    st.session_state.pop(f"quiz_q{i}", None)
            except Exception:
                st.error("Could not create the quiz format. Please click Generate Quiz again.")

# ==========================================
# 10. DISPLAY RESULTS / INTERACTIVE QUIZ
# ==========================================

if st.session_state.quiz_questions:

    st.divider()
    st.markdown('<div class="section-title">📋 Practice Quiz</div>', unsafe_allow_html=True)
    st.write("Pick one answer for each question, then click Submit Answers.")

    for i, q in enumerate(st.session_state.quiz_questions):
        st.markdown(f"**Question {i + 1}: {q['question']}**")
        st.radio(
            "Choose your answer:",
            q["options"],
            key=f"quiz_q{i}",
            index=None,
            label_visibility="collapsed",
            disabled=st.session_state.quiz_submitted
        )
        st.write("")

    if not st.session_state.quiz_submitted:
        if st.button("✅ Submit Answers", use_container_width=True):
            unanswered = [
                i + 1 for i in range(len(st.session_state.quiz_questions))
                if st.session_state.get(f"quiz_q{i}") is None
            ]
            if unanswered:
                st.warning(f"Please answer question(s): {', '.join(map(str, unanswered))}")
            else:
                st.session_state.quiz_submitted = True
                st.rerun()

    if st.session_state.quiz_submitted:
        st.divider()
        st.markdown('<div class="section-title">🎯 Quiz Result</div>', unsafe_allow_html=True)

        score = 0

        for i, q in enumerate(st.session_state.quiz_questions):
            picked = st.session_state.get(f"quiz_q{i}", "")
            picked_letter = picked.split(".")[0].strip().upper()
            correct_letter = str(q["correct_answer"]).strip().upper()
            correct_option = next(
                (o for o in q["options"] if o.strip().upper().startswith(correct_letter + ".")),
                correct_letter
            )

            if picked_letter == correct_letter:
                score += 1
                st.success(f"Q{i + 1}: Correct ✅  Your answer: {picked}")
            else:
                st.error(f"Q{i + 1}: Wrong ❌  Your answer: {picked}  |  Correct answer: {correct_option}")

            if q.get("explanation"):
                st.caption(q["explanation"])

        total = len(st.session_state.quiz_questions)
        st.subheader(f"Your Score: {score} / {total}")

        if score == total:
            st.balloons()
            st.success("Excellent! You got everything correct.")
        elif score >= 3:
            st.info("Good job! Review the ones you missed above.")
        else:
            st.warning("Keep practicing. Read the explanations and try again.")

        if st.button("🔄 Try Again", use_container_width=True):
            st.session_state.quiz_submitted = False
            for i in range(10):
                st.session_state.pop(f"quiz_q{i}", None)
            st.rerun()

elif st.session_state.result:

    st.divider()
    st.markdown('<div class="section-title">✨ AI Generated Results</div>', unsafe_allow_html=True)
    st.subheader(st.session_state.heading)

    with st.container(border=True):
        st.markdown(st.session_state.result)

# ==========================================
# 11. FOOTER
# ==========================================

st.divider()
st.markdown(
    '<div class="footer">AI-Powered Study Assistant | Powered by Python, Streamlit and Google Gemini</div>',
    unsafe_allow_html=True
)
