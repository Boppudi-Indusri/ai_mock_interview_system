import os
from typing import TypedDict
from langgraph.graph import StateGraph, END

class InterviewState(TypedDict, total=False):
    role: str
    difficulty: str
    question: str
    answer: str
    score: int
    feedback: str

def get_llm():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            google_api_key=api_key,
            temperature=0.4,
        )
    except Exception:
        return None

def question_node(state: InterviewState):
    llm = get_llm()
    if llm:
        prompt = (
            f"Act as a professional technical interviewer. Generate ONE clear "
            f"{state['difficulty']} difficulty interview question for the role "
            f"{state['role']}. Do not include the answer. Return only the question."
        )
        result = llm.invoke(prompt)
        return {"question": result.content.strip()}
    samples = {
        "Python Developer": "What is the difference between a list and a tuple in Python?",
        "Full Stack Developer": "Explain how a frontend application communicates with a backend REST API.",
        "Data Analyst": "What is the difference between INNER JOIN and LEFT JOIN in SQL?",
        "Java Developer": "What is the difference between method overloading and method overriding in Java?",
    }
    return {"question": samples.get(state["role"], f"Explain an important concept used in {state['role']}.")}

def evaluation_node(state: InterviewState):
    llm = get_llm()
    if llm:
        prompt = f"""
You are a fair technical interview evaluator.
Role: {state['role']}
Question: {state['question']}
Candidate answer: {state['answer']}

Evaluate the answer. Return exactly this format:
Score: <integer from 0 to 10>
Feedback: <2-4 concise sentences with what was correct and what to improve>
"""
        result = llm.invoke(prompt)
        text = result.content.strip()
        import re
        match = re.search(r"Score:\s*(\d+)", text, re.I)
        score = max(0, min(10, int(match.group(1)))) if match else 5
        feedback_match = re.search(r"Feedback:\s*(.*)", text, re.I | re.S)
        feedback = feedback_match.group(1).strip() if feedback_match else text
        return {"score": score, "feedback": feedback}

    # Basic offline fallback. This is a demo fallback, not an AI assessment.
    words = len(state["answer"].split())
    score = min(10, max(1, words // 8))
    feedback = (
        "Offline demo evaluation: your answer was received. "
        "Add a clear definition, explain how it works, and include a practical example. "
        "Configure GOOGLE_API_KEY to enable Gemini-based evaluation."
    )
    return {"score": score, "feedback": feedback}

def build_question_graph():
    graph = StateGraph(InterviewState)
    graph.add_node("generate_question", question_node)
    graph.set_entry_point("generate_question")
    graph.add_edge("generate_question", END)
    return graph.compile()

def build_evaluation_graph():
    graph = StateGraph(InterviewState)
    graph.add_node("evaluate_answer", evaluation_node)
    graph.set_entry_point("evaluate_answer")
    graph.add_edge("evaluate_answer", END)
    return graph.compile()

question_graph = build_question_graph()
evaluation_graph = build_evaluation_graph()
