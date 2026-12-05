import os
import re
from typing import TypedDict, List
from langgraph.graph import StateGraph, END


class InterviewState(TypedDict, total=False):
    role: str
    difficulty: str
    question: str
    question_number: int
    previous_questions: List[str]
    answer: str
    score: int
    feedback: str


def get_llm():
    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        print("GOOGLE_API_KEY not configured. Using offline questions.")
        return None

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            google_api_key=api_key,
            temperature=0.7,
        )
    except Exception as e:
        print("Gemini initialization error:", e)
        return None


# Different offline questions for each role
SAMPLE_QUESTIONS = {
    "python developer": [
        "What is Python and what are its main features?",
        "What is the difference between a list and a tuple?",
        "What are mutable and immutable data types in Python?",
        "What is the difference between == and is in Python?",
        "What is a dictionary in Python and how do you use it?",
    ],
    "full stack developer": [
        "What is the difference between frontend and backend development?",
        "What is HTML and why is it used?",
        "What is CSS and how does it style a webpage?",
        "What is a REST API?",
        "How does a frontend application communicate with a backend?",
    ],
    "data analyst": [
        "What is data analysis?",
        "What is the difference between INNER JOIN and LEFT JOIN?",
        "What is a primary key in SQL?",
        "What is a Pivot Table in Excel?",
        "What is the difference between a list and a DataFrame in Python?",
    ],
    "java developer": [
        "What are the main features of Java?",
        "What is the difference between JDK, JRE and JVM?",
        "What is method overloading in Java?",
        "What is inheritance in Java?",
        "What is the difference between an interface and an abstract class?",
    ],
}


def question_node(state: InterviewState):
    role = state["role"].strip()
    normalized_role = role.lower()

    question_number = state.get("question_number", 1)
    previous_questions = state.get("previous_questions", [])

    llm = get_llm()

    if llm:
        prompt = f"""
You are a professional technical interviewer.

Generate exactly ONE technical interview question.

Candidate role: {role}
Difficulty: {state['difficulty']}
Question number: {question_number} out of 5.

Previously generated questions:
{previous_questions}

IMPORTANT:
- Generate a completely different question.
- Never repeat or rephrase a previous question.
- Ask about a different technical concept each time.
- Match the candidate's role and difficulty.
- Ask a clear, specific interview question.
- Do not provide an answer.
- Return only the question.
"""

        try:
            result = llm.invoke(prompt)
            question = result.content.strip()

            # Remove accidental quotation marks
            question = question.strip('"').strip("'")

            if question and question not in previous_questions:
                return {"question": question}

            print("Duplicate question generated. Using offline question.")

        except Exception as e:
            print("Question generation error:", e)

    # Offline fallback
    questions = SAMPLE_QUESTIONS.get(
        normalized_role,
        [
            f"What are the main features of {role}?",
            f"Explain an important concept used in {role}.",
            f"What tools are commonly used in {role}?",
            f"How would you solve a technical problem in {role}?",
            f"Explain a practical example related to {role}.",
        ]
    )

    question = questions[(question_number - 1) % len(questions)]

    return {"question": question}


def evaluation_node(state: InterviewState):
    llm = get_llm()

    if llm:
        prompt = f"""
You are a fair technical interview evaluator.

Role: {state['role']}
Question: {state['question']}
Candidate answer: {state['answer']}

Evaluate the answer.

Return exactly this format:
Score: <integer from 0 to 10>
Feedback: <2-4 concise sentences explaining what was correct and what to improve>
"""

        try:
            result = llm.invoke(prompt)
            text = result.content.strip()

            match = re.search(r"Score:\s*(\d+)", text, re.I)
            score = max(0, min(10, int(match.group(1)))) if match else 5

            feedback_match = re.search(
                r"Feedback:\s*(.*)", text, re.I | re.S
            )
            feedback = (
                feedback_match.group(1).strip()
                if feedback_match else text
            )

            return {"score": score, "feedback": feedback}

        except Exception as e:
            print("Evaluation error:", e)

    words = len(state["answer"].split())
    score = min(10, max(1, words // 8))

    feedback = (
        "Offline demo evaluation: your answer was received. "
        "Add a clear definition, explain how it works, "
        "and include a practical example. "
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
