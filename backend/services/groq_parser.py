from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL
from schemas import ResumeAnalysis


SYSTEM_PROMPT = """
You extract structured resume information.
Return only a valid JSON object with exactly these keys:
skills, companies, graduation_year, work_experience.

Rules:
- skills is an array of concise skill names.
- companies is an array of company names, without duplicates.
- graduation_year is an integer or null.
- work_experience is an array of objects with company, start_date, and end_date.
- Use YYYY-MM when possible for dates. Use "present" for an ongoing role.
- Use null when a value is unavailable.
- Do not return, infer, or attempt to identify names, email addresses, or phone numbers.
""".strip()


def parse_resume(masked_text: str) -> ResumeAnalysis:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured")
    if not GROQ_MODEL:
        raise RuntimeError("GROQ_MODEL is not configured")

    client = Groq(api_key=GROQ_API_KEY)
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": masked_text},
        ],
    )

    content = completion.choices[0].message.content
    if not content:
        raise ValueError("Groq returned an empty response")

    return ResumeAnalysis.model_validate_json(content)

