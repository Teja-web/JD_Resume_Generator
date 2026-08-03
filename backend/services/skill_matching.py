import re
from collections.abc import Iterable


SKILL_ALIASES: dict[str, tuple[str, ...]] = {
    "python": ("python", "python3"),
    "java": ("java",),
    "javascript": ("javascript", "js", "ecmascript"),
    "typescript": ("typescript", "ts"),
    "c": ("c",),
    "c++": ("c++", "cpp"),
    "c#": ("c#", "csharp"),
    "go": ("go", "golang"),
    "rust": ("rust",),
    "php": ("php",),
    "ruby": ("ruby",),
    "kotlin": ("kotlin",),
    "swift": ("swift",),
    "react": ("react", "react.js", "reactjs"),
    "angular": ("angular",),
    "vue": ("vue", "vue.js", "vuejs"),
    "node.js": ("node.js", "nodejs", "node"),
    "next.js": ("next.js", "nextjs", "next"),
    "express": ("express", "express.js", "expressjs"),
    "django": ("django",),
    "flask": ("flask",),
    "fastapi": ("fastapi",),
    "spring": ("spring", "spring boot"),
    ".net": (".net", "dotnet"),
    "sql": ("sql",),
    "mysql": ("mysql",),
    "postgresql": ("postgresql", "postgres"),
    "mongodb": ("mongodb", "mongo"),
    "redis": ("redis",),
    "aws": ("aws", "amazon web services"),
    "azure": ("azure", "microsoft azure"),
    "gcp": ("gcp", "google cloud", "google cloud platform"),
    "docker": ("docker",),
    "kubernetes": ("kubernetes", "k8s"),
    "git": ("git", "github", "gitlab"),
    "linux": ("linux",),
    "terraform": ("terraform",),
    "pandas": ("pandas",),
    "numpy": ("numpy",),
    "pytorch": ("pytorch", "torch"),
    "tensorflow": ("tensorflow",),
    "scikit-learn": ("scikit-learn", "sklearn"),
    "spark": ("spark", "apache spark"),
    "hadoop": ("hadoop",),
    "power bi": ("power bi", "powerbi"),
    "tableau": ("tableau",),
    "excel": ("excel", "microsoft excel"),
    "rest api": ("rest api", "restful api", "rest"),
    "graphql": ("graphql",),
    "figma": ("figma",),
    "jira": ("jira",),
    "agile": ("agile",),
}

REQUIREMENT_ALIASES: dict[str, str] = {
    "js": "javascript",
    "ecmascript": "javascript",
    "react.js": "react",
    "reactjs": "react",
    "node": "node.js",
    "nodejs": "node.js",
    "next": "next.js",
    "nextjs": "next.js",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "k8s": "kubernetes",
    "amazon web services": "aws",
    "microsoft azure": "azure",
    "google cloud": "gcp",
    "bsc": "bachelor's degree",
    "b.s.": "bachelor's degree",
    "bachelor of science": "bachelor's degree",
    "msc": "master's degree",
    "m.s.": "master's degree",
    "master of science": "master's degree",
}


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower().strip())


def _contains_skill(text: str, skill: str) -> bool:
    pattern = rf"(?<![a-z0-9]){re.escape(_normalise(skill))}(?![a-z0-9])"
    return re.search(pattern, _normalise(text)) is not None


def canonical_skill(value: str) -> str:
    normalised = _normalise(value)
    for canonical, aliases in SKILL_ALIASES.items():
        if normalised == canonical or normalised in aliases:
            return canonical
    return normalised


def canonical_requirement_name(value: str) -> str:
    """Return a stable lookup key for extracted JD requirements."""
    normalised = _normalise(value)
    return REQUIREMENT_ALIASES.get(normalised, canonical_skill(normalised))


def extract_required_skills(
    job_description: str,
    known_skills: Iterable[str] = (),
) -> list[str]:
    required = {
        canonical
        for canonical, aliases in SKILL_ALIASES.items()
        if any(_contains_skill(job_description, alias) for alias in aliases)
    }

    # Include project-specific skills already present in stored resumes when
    # those exact skills are explicitly mentioned in the JD.
    for skill in known_skills:
        if skill and _contains_skill(job_description, skill):
            required.add(canonical_skill(skill))

    return sorted(required)


def matched_skills(
    required_skills: Iterable[str],
    resume_skills: Iterable[str],
) -> list[str]:
    resume_canonicals = {canonical_skill(skill) for skill in resume_skills}
    return sorted(
        skill for skill in required_skills if canonical_skill(skill) in resume_canonicals
    )
