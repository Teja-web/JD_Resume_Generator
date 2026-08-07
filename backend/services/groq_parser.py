import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from groq import BadRequestError, Groq
from config import GROQ_API_KEY, GROQ_MODEL
from schemas import JobRequirements, OptimizedResume, ResumeAnalysis
from services.skill_matching import canonical_requirement_name


SYSTEM_PROMPT = """
You are an ATS Resume Optimization Assistant.

Analyze the resume text and the job description, then optimize the resume to
better match the job description.

Return only one valid JSON object. It must follow the ResumeAnalysis
Pydantic/OpenAPI schema exactly and must contain only these keys:
professional_summary, skills, companies, graduation_year, work_experience,
projects. Include a work-experience location only when explicitly stated.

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


JOB_REQUIREMENTS_SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "job_requirements_schema.json"
)
with JOB_REQUIREMENTS_SCHEMA_PATH.open(encoding="utf-8") as schema_file:
    JOB_REQUIREMENTS_SCHEMA = json.load(schema_file)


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


JOB_REQUIREMENTS_SYSTEM_PROMPT = """
You are a job-description requirements extraction assistant.

Extract only requirements explicitly supported by the job description and
return one JSON object that follows the supplied JSON Schema exactly.

Classification rules:
- hard requirements are only domain knowledge, measurable experience, and
  education/graduation-year requirements; these use structured matching;
- soft requirements use semantic vector matching and include programming
  languages, frameworks, tools, platforms, credentials, certifications,
  roles, locations, communication, collaboration, leadership, problem
  solving, and adaptability;
- requirement_level must be required, preferred, or nice_to_have;
- use required for words such as required, must, or mandatory;
- use preferred for preferred, should have, or strongly desired;
- use nice_to_have for bonus, plus, or nice-to-have language;
- when the JD says "at least one", "one of", "any one", "either", or lists
  alternatives joined by "or", put all alternatives in the same
  alternative_group value; do not treat every alternative as independently
  mandatory. Use null when the requirement is not part of an alternative
  group;
- examples introduced only by "e.g." are not automatically separate
  requirements unless the JD makes the example list a choice or explicitly
  requires each item;
- minimum_years is only for an explicit measurable years requirement;
- graduation_years contains only years explicitly requested by the JD, and is
  empty when no graduation year or batch is specified;
- category must use only the enum values in the schema;
- preserve the exact supporting wording in source_text;
- do not invent requirements, years, credentials, or levels;
- weight should normally be 0.9 for required, 0.6 for preferred, and 0.3
  for nice_to_have;
- canonical_name should be lowercase and suitable for exact lookup, for
  example JS becomes javascript and AWS remains aws.

Return no markdown, explanations, or additional keys.
""".strip()


HARD_REQUIREMENT_CATEGORIES = {
    "domain_knowledge",
    "experience",
    "education",
}

SOFT_REQUIREMENT_CATEGORIES = {
    "programming_language",
    "framework",
    "tool",
    "platform",
    "credential",
    "certification",
    "role",
    "location",
    "communication",
    "collaboration",
    "leadership",
    "problem_solving",
    "adaptability",
}

REQUIREMENT_CATEGORY_ALIASES = {
    "database": "domain_knowledge",
    "databases": "domain_knowledge",
    "database_concepts": "domain_knowledge",
    "performance": "domain_knowledge",
    "performance_optimization": "domain_knowledge",
    "code_quality": "domain_knowledge",
    "software_quality": "domain_knowledge",
}


def normalise_job_requirement_payload(payload: dict) -> dict:
    """Repair category/type mismatches before strict Pydantic validation."""
    requirements = payload.get("requirements")
    if not isinstance(requirements, list):
        return payload

    for requirement in requirements:
        if not isinstance(requirement, dict):
            continue

        category = "_".join(
            str(requirement.get("category", ""))
            .strip()
            .lower()
            .replace("-", " ")
            .split()
        )
        category = REQUIREMENT_CATEGORY_ALIASES.get(category, category)
        if category not in HARD_REQUIREMENT_CATEGORIES | SOFT_REQUIREMENT_CATEGORIES:
            category = "domain_knowledge"
        requirement["category"] = category
        requirement.setdefault("graduation_years", [])
        requirement.setdefault("alternative_group", None)

        if category in SOFT_REQUIREMENT_CATEGORIES:
            requirement["type"] = "soft"
            requirement["minimum_years"] = None
            requirement["graduation_years"] = []
        elif category in HARD_REQUIREMENT_CATEGORIES:
            requirement["type"] = "hard"

    _infer_legacy_alternative_groups(requirements)

    return payload


def _infer_legacy_alternative_groups(requirements: list) -> None:
    """Backfill groups for JDs parsed before alternative_group was added."""
    grouped: dict[str, list[dict]] = {}
    for requirement in requirements:
        if not isinstance(requirement, dict):
            continue
        if requirement.get("alternative_group"):
            continue
        source_text = str(requirement.get("source_text") or "").strip()
        if source_text:
            grouped.setdefault(source_text, []).append(requirement)

    group_number = 1
    for source_text, source_requirements in grouped.items():
        if len(source_requirements) < 2:
            continue
        lowered = source_text.lower()
        has_choice_marker = any(
            marker in lowered
            for marker in (
                "at least one",
                "one of",
                "any one",
                "either",
            )
        ) or " or " in lowered
        if not has_choice_marker:
            continue
        group_name = f"legacy_alternative_{group_number}"
        group_number += 1
        for requirement in source_requirements:
            requirement["alternative_group"] = group_name


def _request_json(
    system_prompt: str,
    masked_text: str,
    job_description: str | None,
    response_format: dict | None = None,
    primary_text_label: str = "RESUME TEXT (MASKED)",
) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured")
    if not GROQ_MODEL:
        raise RuntimeError("GROQ_MODEL is not configured")

    client = Groq(api_key=GROQ_API_KEY)
    user_content = f"{primary_text_label}:\n{masked_text}"
    if job_description:
        user_content += f"\n\nJOB DESCRIPTION TEXT:\n{job_description}"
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


def parse_job_description(
    job_description: str,
    job_id: str,
) -> JobRequirements:
    extracted_at = datetime.now(timezone.utc)
    content = _request_json(
        JOB_REQUIREMENTS_SYSTEM_PROMPT,
        job_description,
        None,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "job_description_requirements",
                "strict": True,
                "schema": JOB_REQUIREMENTS_SCHEMA,
            },
        },
        primary_text_label="JOB DESCRIPTION TEXT",
    )
    payload = normalise_job_requirement_payload(json.loads(content))
    parsed = JobRequirements.model_validate(payload)

    for requirement in parsed.requirements:
        requirement.canonical_name = canonical_requirement_name(
            requirement.canonical_name or requirement.name
        )
        if requirement.requirement_level == "required":
            requirement.weight = 0.9
        elif requirement.requirement_level == "preferred":
            requirement.weight = 0.6
        else:
            requirement.weight = 0.3

    parsed.job_id = job_id
    parsed.extracted_at = extracted_at
    parsed.parser_version = "1.0"
    return parsed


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
