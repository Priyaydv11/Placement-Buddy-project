"""Transparent, rule/keyword-based resume analysis (no paid AI API needed)."""
import re

SKILLS = [
    "python", "java", "javascript", "typescript", "react", "next.js", "node.js", "express",
    "fastapi", "django", "flask", "spring boot", "angular", "vue",
    "mongodb", "mysql", "postgresql", "redis", "sql",
    "html", "css", "tailwind", "rest api", "graphql",
    "git", "github", "docker", "kubernetes", "aws", "azure", "gcp", "linux", "ci/cd",
    "machine learning", "deep learning", "data analysis", "pandas", "numpy",
    "scikit-learn", "tensorflow", "pytorch", "power bi", "tableau", "excel",
    "c++", "c#", "c", "go", "rust", ".net",
    "data structures", "algorithms", "oop", "microservices", "agile", "scrum", "figma",
    "communication", "leadership", "problem solving", "teamwork",
]

SKILL_ALIASES = {
    "nextjs": "next.js",
    "nodejs": "node.js",
    "tailwindcss": "tailwind",
    "postgres": "postgresql",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "cicd": "ci/cd",
    "amazon web services": "aws",
    "google cloud": "gcp",
    "microsoft azure": "azure",
    "asp.net": ".net",
    "dsa": "data structures",
    "object oriented programming": "oop",
    "object-oriented programming": "oop",
    "k8s": "kubernetes",
    "sklearn": "scikit-learn",
}

SOFT_SKILLS = {"communication", "leadership", "problem solving", "teamwork", "agile", "scrum"}
SECTIONS = [
    "summary", "objective", "education", "experience", "work experience",
    "projects", "skills", "certifications", "achievements",
]


def _skill_pattern(token: str) -> str:
    if token == "c":  # single letter: avoid "C++", "C#", "c.s.e", "objective-c"
        return r"(?<![a-z0-9.+#-])c(?![a-z0-9+#]|\.[a-z])"
    if token == "c#":
        return r"(?<![a-z0-9])c\#(?![a-z0-9])"
    if token == "c++":
        return r"(?<![a-z0-9])c\+\+(?![a-z0-9])"
    return r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])"


def find_skills(text: str) -> set:
    lower = text.lower()
    found = set()
    for s in SKILLS:
        if re.search(_skill_pattern(s), lower):
            found.add(s)
    for alias, canonical in SKILL_ALIASES.items():
        if re.search(_skill_pattern(alias), lower):
            found.add(canonical)
    return found


def analyze_text(text: str) -> dict:
    lower = text.lower()
    found = sorted(find_skills(text))
    section_map = {
        h.title(): "Detected"
        for h in SECTIONS
        if re.search(r"\b" + re.escape(h) + r"\b", lower)
    }
    words = len(text.split())
    issues, tips = [], []
    if words < 150:
        issues.append("Resume content appears short; add measurable details about your work and projects.")
    if not any(x in lower for x in ["experience", "internship", "employment"]):
        issues.append("No experience section was detected.")
    if not any(x in lower for x in ["education", "university", "college", "bachelor", "degree"]):
        issues.append("Education details were not detected.")
    if not found:
        issues.append("No recognized technical or soft skills were detected.")
    if not re.search(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", text):
        issues.append("An email address was not detected.")
    tips.extend([
        "Use action verbs and quantify achievements wherever possible.",
        "Tailor the skills and project descriptions to each job description.",
        "Keep headings clear and use a simple, ATS-readable layout.",
    ])
    score = max(35, min(98, 65 + len(found) * 2 + len(section_map) * 2 - len(issues) * 5))
    return {
        "score": score,
        "ats_analysis": {
            "is_ats_friendly": len(issues) <= 2,
            "issues": issues,
            "recommendations": tips,
        },
        "skills": {
            "all_skills": found,
            "technical_skills": [s for s in found if s not in SOFT_SKILLS],
            "soft_skills": [s for s in found if s in SOFT_SKILLS],
        },
        "sections": section_map,
        "word_count": words,
        "summary": (
            f"Your resume contains {words} words and {len(found)} recognized skills. "
            "Review the recommendations to improve clarity and job alignment."
        ),
        "strengths": [f"{len(found)} relevant skills identified"]
        + ([f"{len(section_map)} resume sections detected"] if section_map else []),
        "suggestions": tips,
    }
