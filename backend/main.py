from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Interview
from .ai_engine import question_graph, evaluation_graph

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Mock Interview API", version="1.0.0")

class StartRequest(BaseModel):
    role: str = Field(min_length=2, max_length=100)
    difficulty: str = Field(default="Beginner", pattern="^(Beginner|Intermediate|Advanced)$")

class AnswerRequest(BaseModel):
    interview_id: int
    answer: str = Field(min_length=1, max_length=10000)

@app.get("/")
def home():
    return {"message": "AI Mock Interview API is running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok"}



@app.post("/interviews/start")
def start_interview(payload: StartRequest, db: Session = Depends(get_db)):
    questions = []
    previous_questions = []

    for i in range(5):
        result = question_graph.invoke({
            "role": payload.role,
            "difficulty": payload.difficulty,
            "question_number": i + 1,
            "previous_questions": previous_questions
        })

        question = result["question"]

        interview = Interview(
            role=payload.role,
            difficulty=payload.difficulty,
            question=question
        )

        db.add(interview)
        db.commit()
        db.refresh(interview)

        questions.append({
            "interview_id": interview.id,
            "question": question
        })

        previous_questions.append(question)

    return {
        "role": payload.role,
        "difficulty": payload.difficulty,
        "questions": questions
    }

@app.post("/interviews/answer")
def submit_answer(payload: AnswerRequest, db: Session = Depends(get_db)):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    result = evaluation_graph.invoke({
        "role": interview.role,
        "question": interview.question,
        "answer": payload.answer
    })
    interview.answer = payload.answer
    interview.score = result["score"]
    interview.feedback = result["feedback"]
    db.commit()
    db.refresh(interview)

    return {
        "interview_id": interview.id,
        "score": interview.score,
        "feedback": interview.feedback
    }

@app.get("/interviews")
def interview_history(db: Session = Depends(get_db)):
    records = db.query(Interview).order_by(Interview.id.desc()).limit(50).all()
    return [
        {
            "id": item.id,
            "role": item.role,
            "difficulty": item.difficulty,
            "question": item.question,
            "answer": item.answer,
            "score": item.score,
            "feedback": item.feedback,
            "created_at": item.created_at.isoformat() if item.created_at else None
        }
        for item in records
    ]
