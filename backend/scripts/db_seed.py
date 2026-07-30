"""Seed the database with the default demo resumes and job description."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import get_connection, initialize_database  # noqa: E402
from psycopg.types.json import Jsonb  # noqa: E402


QUALCOMM_JD = """Engineer / Associate Engineer – AI Platform
Qualcomm India Private Limited | Enterprise AI Team

Role: Engineer / Associate Engineer – AI Platform
Location: Hyderabad, Telangana, India
Job Type: Full-Time
Experience Level: 0–1 year (exceptional fresh graduates encouraged to apply)
Preferred Batch: 2026 (2024 / 2025 graduates also considered)

Education
B.E. / B.Tech / M.E. / M.Tech in Computer Science, Information Systems, Engineering, or related field.

About the Role
This role sits within Qualcomm's Enterprise AI team, which focuses on accelerating AI adoption across the
organization by building end-to-end AI solutions. The team's work centers on intelligent automation and
developer productivity tools that support Qualcomm's broader engineering organization. As an Engineer /
Associate Engineer on this team, you would help design and build backend systems and Generative AI
capabilities — including RAG pipelines, AI agents, and prompt/context-engineering solutions — deployed on
cloud infrastructure.

Key Responsibilities
• Develop and enhance AI-based software tools, backend services, and internal platforms used by Qualcomm engineering teams.
• Work on Generative AI use cases such as LLM-powered applications, AI agents, RAG-based knowledge systems, and intelligent automation workflows.
• Write, test, and debug clean, efficient, and scalable code following good engineering, security, and maintainability practices.
• Collaborate with senior engineers and cross-functional teams to translate technical requirements into scalable AI platform features.
• Contribute to backend and data-engineering work supporting AI systems, including APIs, data pipelines, and orchestration frameworks.

Required Qualifications
• Bachelor's or Master's degree in Computer Science, Information Systems, Engineering, or a related field from a reputed institution.
• Strong academic record — a CGPA/GPA of roughly 8.5+ is preferred.
• 0–1 year of experience; exceptional fresh graduates are encouraged.
• Solid foundation in Data Structures & Algorithms, Operating Systems, Computer Networks, DBMS, and Object-Oriented Programming.
• Demonstrated ability to write clean, efficient, scalable code with strong problem-solving skills.
• Good understanding of backend systems, software engineering principles, and development best practices.
• Genuine interest in learning AI technologies and applying them to build practical software solutions.

Skills That Are a Plus
• Programming: Python, Java (preferred), C++, or a similar language.
• Backend Development: REST APIs, FastAPI/Flask, microservices, distributed systems, and software design principles.
• Databases: SQL, NoSQL, data modeling, and vector databases.
• Data Engineering: ETL pipelines, data processing, and data management fundamentals.
• AI & Machine Learning: ML fundamentals, basic deep learning concepts, and hands-on exposure to Generative AI.
• LLMs: Prompt engineering, context engineering, RAG, AI agents, embeddings, and model-orchestration frameworks.
• Cloud & DevOps: Docker, Kubernetes, Git, CI/CD, and AWS, Azure, or GCP.
• Software Engineering: Debugging, system-design fundamentals, testing practices, and Git.

Growth & Learning
• Hands-on exposure to enterprise-scale AI systems, LLM applications, RAG pipelines, and developer-productivity tooling.
• Collaboration across engineering, systems, hardware, architecture, and testing teams.
• Potential progression toward Software Engineer, AI Platform Engineer, Backend Engineer, or ML/AI Infrastructure Engineer.

Note: This study/reference copy was compiled from cached listing details and job-aggregator postings. Verify current openings and exact requirements directly on careers.qualcomm.com."""


RESUMES = [
    {
        "name": "Aarav Sharma", "email": "aarav.sharma@example.com", "phone": "+91-9000000001",
        "file_name": "aarav_sharma_full_stack_developer.pdf", "title": "Full Stack Developer",
        "graduation_year": 2025, "years_of_experience": 1, "companies": ["Nova Web Labs"],
        "skills": ["Python", "JavaScript", "TypeScript", "React", "Node.js", "FastAPI", "REST APIs", "PostgreSQL", "Docker", "Git"],
        "summary": "Full Stack Developer experienced in responsive web applications, REST APIs, and data-backed services using React, TypeScript, Node.js, Python, FastAPI, PostgreSQL, Docker, and Git.",
        "work": "Nova Web Labs — Full Stack Developer (2025-01 to present): Built React and TypeScript interfaces; developed FastAPI and Node.js REST APIs; integrated PostgreSQL data models; added Docker-based development and automated tests.",
        "projects": "Candidate Portal — Developed a full-stack recruitment portal with React, FastAPI, PostgreSQL, authentication, search, and Docker deployment.\n\nInventory Dashboard — Built a TypeScript and Node.js dashboard with REST APIs, role-based access, PostgreSQL reports, and responsive data tables.\n\nTask Collaboration Board — Created a React application with reusable components, task filtering, API integration, and Git-based delivery.",
    },
    {
        "name": "Diya Patel", "email": "diya.patel@example.com", "phone": "+91-9000000002",
        "file_name": "diya_patel_machine_learning_engineer.pdf", "title": "Machine Learning Engineer",
        "graduation_year": 2024, "years_of_experience": 1, "companies": ["Insight Analytics"],
        "skills": ["Python", "Scikit-learn", "Pandas", "NumPy", "SQL", "MLflow", "FastAPI", "Docker", "Git", "Statistics"],
        "summary": "Machine Learning Engineer experienced in data preparation, supervised learning, model evaluation, experiment tracking, and Python prediction APIs.",
        "work": "Insight Analytics — Machine Learning Engineer (2024-07 to 2025-06): Built classification and regression pipelines with Python, Pandas, NumPy, and Scikit-learn; tracked experiments with MLflow; exposed inference through FastAPI and Docker.",
        "projects": "Customer Churn Prediction — Created an end-to-end ML pipeline with SQL feature extraction, model evaluation, experiment tracking, and a containerized prediction API.\n\nDemand Forecasting — Trained regression models with Pandas, NumPy, and Scikit-learn; compared metrics and documented feature engineering decisions.\n\nFraud Risk Classifier — Built a class-imbalance workflow with data validation, cross-validation, precision/recall analysis, and MLflow tracking.",
    },
    {
        "name": "Rohan Mehta", "email": "rohan.mehta@example.com", "phone": "+91-9000000003",
        "file_name": "rohan_mehta_ai_engineer.pdf", "title": "AI Engineer",
        "graduation_year": 2025, "years_of_experience": 1, "companies": ["Cognivance Systems"],
        "skills": ["Python", "PyTorch", "Transformers", "LLMs", "Prompt Engineering", "RAG", "FastAPI", "PostgreSQL", "Docker", "Git"],
        "summary": "AI Engineer focused on practical machine learning and Generative AI applications, retrieval workflows, model evaluation, backend APIs, and containerized deployments.",
        "work": "Cognivance Systems — AI Engineer (2025-02 to present): Built Python services for document retrieval and LLM-assisted question answering; implemented prompt templates, embedding search, FastAPI endpoints, PostgreSQL storage, and Docker workflows.",
        "projects": "Knowledge Assistant — Implemented a RAG prototype using document chunking, embeddings, vector retrieval, prompt engineering, and a FastAPI service.\n\nIncident Triage Agent — Built a Python workflow that classifies incident descriptions, retrieves relevant runbooks, and produces structured response suggestions.\n\nModel Evaluation Harness — Created an evaluation service for comparing prompts, retrieval quality, response grounding, and latency across LLM experiments.",
    },
    {
        "name": "Ananya Rao", "email": "ananya.rao@example.com", "phone": "+91-9000000004",
        "file_name": "ananya_rao_ai_developer.pdf", "title": "AI Developer",
        "graduation_year": 2025, "years_of_experience": 1, "companies": ["BrightMind Technologies"],
        "skills": ["Python", "OpenAI APIs", "Prompt Engineering", "AI Agents", "RAG", "LangChain", "REST APIs", "MongoDB", "Docker", "Git"],
        "summary": "AI Developer experienced in LLM-powered applications, prompt-driven workflows, retrieval-augmented prototypes, and reliable Python backend services.",
        "work": "BrightMind Technologies — AI Developer (2025-01 to present): Developed LLM application features, agent workflows, prompt templates, REST APIs, and MongoDB-backed services; added Docker packaging and Git-based review practices.",
        "projects": "Support Copilot — Built an AI support assistant with retrieval, tool-calling agents, prompt evaluation, MongoDB conversation storage, and a Python API.\n\nMeeting Notes Assistant — Developed an LLM workflow that summarizes notes, extracts action items, and returns validated JSON through a REST API.\n\nFAQ Agent Builder — Created reusable prompt and retrieval components for configuring domain-specific AI agents and testing their responses.",
    },
    {
        "name": "Kabir Singh", "email": "kabir.singh@example.com", "phone": "+91-9000000005",
        "file_name": "kabir_singh_vibe_coding_cleaning_specialist.pdf", "title": "Vibe Coding Cleaning Specialist",
        "graduation_year": 2024, "years_of_experience": 1, "companies": ["CodeCraft Studio"],
        "skills": ["Python", "JavaScript", "Code Review", "Debugging", "Refactoring", "REST APIs", "SQL", "Git", "Testing", "Docker"],
        "summary": "Vibe Coding Cleaning Specialist focused on turning rapid prototypes into maintainable software through debugging, refactoring, testing, API cleanup, and version-controlled engineering practices.",
        "work": "CodeCraft Studio — Vibe Coding Cleaning Specialist (2024-08 to 2025-07): Reviewed AI-assisted code, removed defects, refactored Python and JavaScript services, improved REST API consistency, added SQL validation, and created regression tests.",
        "projects": "Prototype Hardening Toolkit — Built scripts for linting, dependency checks, API smoke tests, code cleanup, and Docker reproducibility.\n\nAPI Refactoring Sprint — Refactored an AI-assisted Python service into smaller modules, standardized error handling, and added regression coverage.\n\nData Cleanup Utility — Developed Python and SQL checks for duplicate records, missing values, invalid formats, and repeatable cleanup reports.",
    },
    {
        "name": "Ishita Nair", "email": "ishita.nair@example.com", "phone": "+91-9000000006",
        "file_name": "ishita_nair_deep_learning_engineer.pdf", "title": "Deep Learning Engineer",
        "graduation_year": 2024, "years_of_experience": 1, "companies": ["VisionStack AI"],
        "skills": ["Python", "PyTorch", "TensorFlow", "Deep Learning", "CNN", "NLP", "CUDA", "SQL", "Docker", "Git"],
        "summary": "Deep Learning Engineer experienced in training and evaluating neural networks for computer vision and NLP tasks, supported by Python data pipelines and reproducible experiments.",
        "work": "VisionStack AI — Deep Learning Engineer (2024-06 to 2025-05): Trained PyTorch and TensorFlow models, prepared image and text datasets, evaluated CNN and NLP experiments, optimized CUDA runs, and packaged inference services with Docker.",
        "projects": "Visual Quality Classifier — Developed a CNN training pipeline with dataset validation, augmentation, experiment tracking, accuracy analysis, and a containerized inference endpoint.\n\nImage Feature Extractor — Implemented a PyTorch pipeline for batch image preprocessing, feature extraction, embedding storage, and inference benchmarking.\n\nText Intent Classifier — Trained and evaluated an NLP model with tokenization, dataset balancing, confusion-matrix analysis, and reproducible configuration.",
    },
    {
        "name": "Vikram Joshi", "email": "vikram.joshi@example.com", "phone": "+91-9000000007",
        "file_name": "vikram_joshi_sde.pdf", "title": "Software Development Engineer",
        "graduation_year": 2025, "years_of_experience": 1, "companies": ["Orbit Software"],
        "skills": ["Java", "Python", "Data Structures", "Algorithms", "Spring Boot", "REST APIs", "SQL", "Redis", "Docker", "Git"],
        "summary": "Software Development Engineer with a strong foundation in data structures, algorithms, object-oriented programming, backend services, SQL, testing, and scalable API development.",
        "work": "Orbit Software — Software Development Engineer (2025-01 to present): Implemented Java Spring Boot REST services, optimized SQL queries, added Redis caching, wrote unit tests, debugged production issues, and maintained Docker deployments.",
        "projects": "Order Processing Service — Designed a backend service with Java, Spring Boot, PostgreSQL, Redis, validation, unit tests, and Docker Compose.\n\nURL Shortener API — Implemented REST endpoints, SQL persistence, input validation, caching, and unit tests using Java and Spring Boot.\n\nAlgorithm Practice Service — Built a service exposing data-structure and algorithm exercises with clean object-oriented design and automated tests.",
    },
    {
        "name": "Meera Kulkarni", "email": "meera.kulkarni@example.com", "phone": "+91-9000000008",
        "file_name": "meera_kulkarni_associate_engineer_intern.pdf", "title": "Associate Engineer Intern",
        "graduation_year": 2026, "years_of_experience": 0, "companies": ["TechBridge Labs"],
        "skills": ["Python", "Java", "C++", "Data Structures", "Algorithms", "OOP", "SQL", "Linux", "Git", "REST APIs"],
        "summary": "Computer Science graduate candidate and Associate Engineer Intern with strong core CS fundamentals, Python and Java programming, SQL, Linux, REST APIs, and problem-solving experience.",
        "work": "TechBridge Labs — Associate Engineer Intern (2025-06 to present): Implemented Python utilities, supported Java REST API development, wrote SQL queries, debugged Linux services, and documented test cases with senior engineers.",
        "projects": "Campus Resource API — Built a Python REST API with SQL persistence, input validation, automated tests, Git workflows, and Linux deployment notes.\n\nLibrary Management System — Implemented Java classes for books, members, lending, search, and validation using object-oriented programming.\n\nNetwork Monitor Utility — Created a C++ and Linux utility for recording service availability, parsing logs, and reporting connection failures.",
    },
    {
        "name": "Arjun Verma", "email": "arjun.verma@example.com", "phone": "+91-9000000009",
        "file_name": "arjun_verma_llm_intern.pdf", "title": "LLM Intern",
        "graduation_year": 2026, "years_of_experience": 0, "companies": ["Nexa Research"],
        "skills": ["Python", "LLMs", "Prompt Engineering", "RAG", "Embeddings", "LangChain", "FastAPI", "Vector Databases", "Git", "Docker"],
        "summary": "LLM Intern with project experience in prompt engineering, embeddings, retrieval-augmented generation, Python APIs, vector databases, and evaluation of LLM application workflows.",
        "work": "Nexa Research — LLM Intern (2025-07 to present): Tested prompts, prepared document chunks, evaluated embeddings and retrieval quality, implemented FastAPI experiments, and documented reproducible Git and Docker workflows.",
        "projects": "Research Paper Q&A — Created a RAG experiment with PDF text extraction, embeddings, vector search, prompt templates, answer evaluation, and a FastAPI demo.\n\nPrompt Evaluation Notebook — Compared prompt variants for summarization and question answering using labeled examples, response scoring, and error analysis.\n\nDocument Embedding Service — Built a Python service for chunking documents, generating embeddings, storing vectors, and retrieving context for an LLM.",
    },
    {
        "name": "Sana Khan", "email": "sana.khan@example.com", "phone": "+91-9000000010",
        "file_name": "sana_khan_data_analyst.pdf", "title": "Data Analyst",
        "graduation_year": 2024, "years_of_experience": 1, "companies": ["MarketLens Analytics"],
        "skills": ["Python", "SQL", "Pandas", "NumPy", "ETL", "Data Visualization", "Statistics", "Power BI", "PostgreSQL", "Git"],
        "summary": "Data Analyst experienced in SQL analysis, Python data processing, ETL workflows, statistical exploration, dashboarding, and communicating actionable findings from structured datasets.",
        "work": "MarketLens Analytics — Data Analyst (2024-07 to 2025-06): Built SQL reports, cleaned data with Python and Pandas, supported ETL pipelines, created Power BI dashboards, validated PostgreSQL datasets, and documented analytical findings.",
        "projects": "Operations Insights Pipeline — Designed an ETL workflow with Python and SQL, quality checks, PostgreSQL storage, statistical summaries, and Power BI reporting.\n\nSales Performance Dashboard — Analyzed monthly sales data with SQL and Pandas, calculated key metrics, and created Power BI views for regional trends.\n\nData Quality Monitor — Built validation queries and Python reports for missing values, duplicate rows, invalid dates, and pipeline completeness.",
    },
]


def resume_text(resume: dict) -> str:
    return (
        f"{resume['name']}\n{resume['title']}\n\n"
        f"Professional Summary\n{resume['summary']}\n\n"
        f"Skills\n{', '.join(resume['skills'])}\n\n"
        f"Work Experience\n{resume['work']}\n\n"
        f"Projects\n{resume['projects']}\n\n"
        f"Education\nBachelor of Technology in Computer Science, {resume['graduation_year']}"
    )


def seed_database() -> None:
    initialize_database()
    with get_connection() as connection, connection.cursor() as cursor:
        file_names = [resume["file_name"] for resume in RESUMES]
        emails = [resume["email"] for resume in RESUMES]

        # Remove only records created by this seed, making the command rerunnable.
        cursor.execute(
            """
            DELETE FROM resume_job_descriptions
            WHERE resume_id IN (SELECT id FROM resumes WHERE file_name = ANY(%s));
            """,
            (file_names,),
        )
        cursor.execute("DELETE FROM resumes WHERE file_name = ANY(%s);", (file_names,))
        cursor.execute("DELETE FROM users WHERE email = ANY(%s);", (emails,))
        cursor.execute(
            "DELETE FROM job_descriptions WHERE file_name = %s;",
            ("qualcomm_ai_platform_engineer.pdf",),
        )

        for resume in RESUMES:
            source_text = resume_text(resume)
            masked_text = (
                source_text.replace(resume["name"], "[NAME]")
                .replace(resume["email"], "[EMAIL]")
                .replace(resume["phone"], "[PHONE]")
            )
            cursor.execute(
                "INSERT INTO users (name, email, phone) VALUES (%s, %s, %s) RETURNING U_id;",
                (resume["name"], resume["email"], resume["phone"]),
            )
            user_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO resumes (
                    user_id, file_name, file_path, resume_text, masked_text,
                    skills, companies, number_of_companies, graduation_year,
                    years_of_experience, "match"
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """,
                (
                    user_id, resume["file_name"],
                    f"seed://resumes/{resume['file_name']}", source_text, masked_text,
                    Jsonb(resume["skills"]), Jsonb(resume["companies"]),
                    len(resume["companies"]), resume["graduation_year"],
                    resume["years_of_experience"], "NO",
                ),
            )

        cursor.execute(
            "INSERT INTO job_descriptions (file_name, file_path, jd_text) VALUES (%s, %s, %s);",
            (
                "qualcomm_ai_platform_engineer.pdf",
                "seed://job_descriptions/qualcomm_ai_platform_engineer.pdf",
                QUALCOMM_JD,
            ),
        )

    print(f"Database seed complete: {len(RESUMES)} resumes and 1 job description inserted.")


if __name__ == "__main__":
    seed_database()
