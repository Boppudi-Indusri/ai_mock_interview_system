# AI Mock Interview System

A beginner-friendly AI mock interview application built with Python, FastAPI, Streamlit, LangChain, LangGraph, Gemini and SQLAlchemy.

## Features
- Select a technical job role and difficulty.
- Generate an interview question.
- Submit an answer and receive a score and feedback.
- Save interview attempts and view history.
- Uses SQLite locally by default; supports MySQL through `DATABASE_URL`.
- Uses a basic offline fallback if `GOOGLE_API_KEY` is not configured. Gemini is used when the key is present.

## Architecture

```mermaid
flowchart TD
    A[Candidate] --> B[Streamlit Frontend]
    B --> C[FastAPI Backend]
    C --> D[LangGraph Workflow]
    D --> E[LangChain]
    E --> F[Gemini LLM]
    C --> G[(MySQL or SQLite)]
    G --> C
    C --> B
    B --> H[Score and Feedback]
```

## Run locally (Windows PowerShell)

1. Install Python 3.11 or newer.
2. Extract the ZIP and open the `AI_Mock_Interview` folder in VS Code.
3. Open PowerShell in that folder and create a virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Copy `.env.example` to `.env`. Add your Gemini API key to `GOOGLE_API_KEY`. You can leave it blank to test the offline fallback.
5. Start the backend in terminal 1:

```powershell
uvicorn backend.main:app --reload
```

6. Open `http://127.0.0.1:8000/docs` to test the API.
7. Open a second PowerShell terminal in the same folder, activate the environment, then run:

```powershell
streamlit run frontend/app.py
```

8. Open the Streamlit URL shown in the terminal, usually `http://localhost:8501`.

## Configure MySQL locally

Create a database in MySQL Workbench:

```sql
CREATE DATABASE mock_interview;
```

Set `DATABASE_URL` in `.env` (replace the sample values):

```text
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/mock_interview
```

Restart the backend. SQLAlchemy creates the `interviews` table automatically.

## Deploy on Render

Deploy the backend and frontend as two separate Render Web Services.

### Backend service
- Connect your GitHub repository.
- Runtime: Python.
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- Add environment variables:
  - `GOOGLE_API_KEY` = your Gemini API key
  - `DATABASE_URL` = your hosted MySQL connection URL (optional; without it the service uses a local SQLite file, which is not durable on Render)

After deployment, copy the backend URL, for example `https://your-api.onrender.com`.

### Frontend service
- Create another Web Service from the same GitHub repository.
- Build command: `pip install -r requirements.txt`
- Start command: `streamlit run frontend/app.py --server.port $PORT --server.address 0.0.0.0`
- Add environment variable:
  - `API_URL` = your backend URL, with no trailing slash, e.g. `https://your-api.onrender.com`

Deploy and open the frontend service URL.

### Database note
For persistent production data, use a hosted MySQL provider and set its connection string as `DATABASE_URL` in the backend service. Do not rely on a local SQLite file for persistent Render storage. Check your database provider's SSL requirements and connection-string format.

## Push to GitHub

Create an empty GitHub repository, then run:

```powershell
git init
git add .
git commit -m "Initial AI Mock Interview System"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/ai-mock-interview-system.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username.

## Important
- Never upload `.env` or expose your API key in GitHub.
- The offline fallback is only for testing; it is not a real AI evaluation.
- This is a starter project. Add authentication, input rate limits, stronger evaluation rubrics, tests and database migrations before production use.
