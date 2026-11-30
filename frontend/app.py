import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(page_title="AI Mock Interview", page_icon="🎯", layout="centered")
st.title("🎯 AI Mock Interview System")
st.write("Practice technical interviews and receive feedback on your answers.")

with st.sidebar:
    st.header("Interview setup")
    role = st.selectbox(
        "Choose your role",
        ["Python Developer", "Full Stack Developer", "Data Analyst", "Java Developer"]
    )
    difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
    st.caption("Questions are generated using Gemini when GOOGLE_API_KEY is configured.")

if "interview_id" not in st.session_state:
    st.session_state.interview_id = None
if "question" not in st.session_state:
    st.session_state.question = None
if "result" not in st.session_state:
    st.session_state.result = None

if st.button("Start interview", type="primary"):
    try:
        response = requests.post(
            f"{API_URL}/interviews/start",
            json={"role": role, "difficulty": difficulty},
            timeout=90
        )
        response.raise_for_status()
        data = response.json()
        st.session_state.interview_id = data["interview_id"]
        st.session_state.question = data["question"]
        st.session_state.result = None
    except requests.RequestException as exc:
        st.error(f"Could not connect to backend: {exc}")

if st.session_state.question:
    st.subheader("Your interview question")
    st.info(st.session_state.question)
    answer = st.text_area("Type your answer", height=180, key="candidate_answer")

    if st.button("Submit answer"):
        if not answer.strip():
            st.warning("Please enter an answer first.")
        else:
            try:
                response = requests.post(
                    f"{API_URL}/interviews/answer",
                    json={
                        "interview_id": st.session_state.interview_id,
                        "answer": answer
                    },
                    timeout=90
                )
                response.raise_for_status()
                st.session_state.result = response.json()
            except requests.RequestException as exc:
                st.error(f"Could not submit answer: {exc}")

if st.session_state.result:
    st.subheader("Your evaluation")
    st.metric("Score", f"{st.session_state.result['score']} / 10")
    st.write(st.session_state.result["feedback"])
    if st.button("Try another question"):
        st.session_state.interview_id = None
        st.session_state.question = None
        st.session_state.result = None
        st.rerun()

st.divider()
st.subheader("Previous interviews")
if st.button("Refresh history"):
    try:
        response = requests.get(f"{API_URL}/interviews", timeout=30)
        response.raise_for_status()
        st.session_state.history = response.json()
    except requests.RequestException as exc:
        st.error(f"Could not load history: {exc}")

for item in st.session_state.get("history", []):
    with st.expander(f"#{item['id']} - {item['role']} - Score: {item['score'] if item['score'] is not None else 'Pending'}"):
        st.write("**Question:**", item["question"])
        st.write("**Answer:**", item["answer"] or "Not answered")
        st.write("**Feedback:**", item["feedback"] or "Pending")
