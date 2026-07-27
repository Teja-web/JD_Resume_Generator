import json
from pathlib import Path
from typing import Any

from groq import BadRequestError, Groq
from config import GROQ_API_KEY, GROQ_MODEL
from schemas import OptimizedResume, ResumeAnalysis


SYSTEM_PROMPT = """
You are an ATS Resume Optimization Assistant.

Analyze the resume text and the job description, then optimize the resume to
better match the job description.

Return only one valid JSON object. It must follow the ResumeAnalysis
Pydantic/OpenAPI schema exactly and must contain only these keys:
professional_summary, skills, companies, graduation_year, work_experience,
projects.

Rules:
- Improve the professional summary using only facts present in the resume.
- Rewrite experience bullets with strong action verbs and ATS-friendly wording.
- Reorder and prioritize skills that are relevant to the job description.
- `companies` must always be an array of plain company-name strings, never
  objects.
- Improve project descriptions by highlighting only technologies and
  achievements already present in the resume.
- Preserve every factual claim from the original resume. Do not change names,
  dates, employers, job titles, technologies, metrics, education, or other
  facts.
- Never invent companies, projects, skills, certifications, education,
  responsibilities, achievements, metrics, or experience.
- Use the job description only to prioritize and phrase existing facts.
- Do not return, infer, or attempt to identify names, email addresses, or phone
  numbers. Personal identifiers may appear as [NAME], [EMAIL], or [PHONE].
- Use YYYY-MM when possible for dates and "present" for an ongoing role.
- Omit unavailable fields and object properties. Never return null, None, or
  empty strings. Arrays may be empty only when the schema requires them.
- Return no markdown, explanations, or additional text.
""".strip()


OPTIMIZED_RESUME_SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "optimized_resume_schema.json"
)
with OPTIMIZED_RESUME_SCHEMA_PATH.open(encoding="utf-8") as schema_file:
    OPTIMIZED_RESUME_SCHEMA = json.load(schema_file)


OPTIMIZED_RESUME_SYSTEM_PROMPT = """
You are an ATS Resume Optimization Assistant.

Use only the masked resume text and the job description to generate an
optimized resume. The response format is supplied separately as a strict JSON
Schema. Follow that schema exactly.

Rules:
- Keep every value factual and sourced from the resume.
- Use the job description to prioritize matching skills and languages, and
  reorder the skills arrays by relevance.
- When the resume contains relevant facts, rewrite experience bullets and
  project descriptions with ATS-friendly wording and action verbs targeted to
  the job description.
- Make meaningful JD-aligned improvements to skills, languages, experience,
  and projects, but never add information that is absent from the resume.
- Do not invent companies, projects, skills, certifications, education,
  responsibilities, achievements, metrics, or experience.
- Preserve dates, organizations, positions, technologies, and metrics.
- Keep personal identifiers masked. Never replace [NAME], [EMAIL], or [PHONE]
  with the original values.
- Use an empty string or empty array when the resume does not contain a value.
- Do not return null, None, markdown, explanations, or additional keys.
""".strip()


def _request_json(
    system_prompt: str,
    masked_text: str,
    job_description: str | None,
    response_format: dict | None = None,
) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured")
    if not GROQ_MODEL:
        raise RuntimeError("GROQ_MODEL is not configured")

    client = Groq(api_key=GROQ_API_KEY)
    user_content = (
        "RESUME TEXT (MASKED):\n"
        f"{masked_text}\n\n"
        "JOB DESCRIPTION TEXT:\n"
        f"{job_description or 'No job description was provided.'}"
    )
    request_kwargs = {
        "model": GROQ_MODEL,
        "temperature": 0,
        "reasoning_effort": "low",
        "include_reasoning": False,
        "max_completion_tokens": 4096,
        "response_format": response_format or {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
    }

    try:
        completion = client.chat.completions.create(**request_kwargs)
    except BadRequestError:
        if not response_format or response_format.get("type") != "json_schema":
            raise

        request_kwargs["response_format"] = {
            **response_format,
            "json_schema": {
                **response_format["json_schema"],
                "strict": False,
            },
        }
        completion = client.chat.completions.create(**request_kwargs)
    content = completion.choices[0].message.content
    if not content:
        raise ValueError("Groq returned an empty response")
    return content


def parse_resume(
    masked_text: str,
    job_description: str | None = None,
) -> ResumeAnalysis:
    content = _request_json(SYSTEM_PROMPT, masked_text, job_description)
    payload = json.loads(content)
    companies = payload.get("companies")
    if isinstance(companies, list):
        payload["companies"] = [
            item
            if isinstance(item, str)
            else item.get("name") or item.get("company")
            for item in companies
            if isinstance(item, str)
            or (
                isinstance(item, dict)
                and isinstance(item.get("name") or item.get("company"), str)
            )
        ]

    return ResumeAnalysis.model_validate(payload)


def parse_optimized_resume(
    masked_text: str,
    job_description: str,
) -> OptimizedResume:
    content = _request_json(
        OPTIMIZED_RESUME_SYSTEM_PROMPT,
        masked_text,
        job_description,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "optimized_resume",
                "strict": True,
                "schema": OPTIMIZED_RESUME_SCHEMA,
            },
        },
    )
    validated: OptimizedResume = OptimizedResume.model_validate_json(content)
    cleaned_payload = _remove_empty_values(
        validated.model_dump(exclude_none=True)
    )
    return OptimizedResume.model_validate(cleaned_payload)


def _remove_empty_values(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned = {
            key: _remove_empty_values(item)
            for key, item in value.items()
        }
        return {
            key: item
            for key, item in cleaned.items()
            if item not in (None, "", [], {})
        }

    if isinstance(value, list):
        cleaned_items = [_remove_empty_values(item) for item in value]
        return [
            item
            for item in cleaned_items
            if item not in (None, "", [], {})
        ]

    return value
