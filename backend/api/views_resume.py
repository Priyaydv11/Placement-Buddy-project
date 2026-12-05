from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .analyzer import analyze_text, find_skills
from .auth_utils import login_required
from .http import error, read_json
from .mongo import get_db
from .parser import extract_resume_text

ALLOWED_EXT = {".pdf", ".docx", ".txt"}


@csrf_exempt
@require_POST
@login_required
def upload(request, user_id):
    file = request.FILES.get("file")
    if file is None:
        return error("No file received (use multipart field 'file')", 400)
    ext = Path(file.name or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        if ext == ".doc":
            return error("Legacy .doc files are not supported. Please save as .docx or .pdf and upload again.", 400)
        return error("Upload a PDF, DOCX, or TXT resume", 400)
    content = file.read()
    if not content:
        return error("The uploaded file is empty", 400)
    if len(content) > settings.MAX_UPLOAD_BYTES:
        return error("Maximum file size is 8 MB", 413)

    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{user_id}_{ObjectId()}{ext}"
    path = settings.UPLOAD_DIR / stored_name
    path.write_bytes(content)

    try:
        text = extract_resume_text(path, ext)
    except Exception as exc:  # noqa: BLE001
        path.unlink(missing_ok=True)
        return error(f"Could not read this document: {exc}", 400)
    if len(text.strip()) < 10:
        path.unlink(missing_ok=True)
        return error("No readable text found. If this is a scanned PDF, run OCR first.", 400)

    now = datetime.now(timezone.utc)
    result = get_db().resumes.insert_one(
        {
            "user_id": user_id,
            "filename": file.name,
            "stored_name": stored_name,
            "file_path": str(path),
            "raw_text": text,
            "created_at": now,
        }
    )
    return JsonResponse(
        {
            "message": "Resume uploaded successfully",
            "resume_id": str(result.inserted_id),
            "filename": file.name,
            "created_at": now.isoformat(),
        }
    )


@require_GET
@login_required
def my_resumes(request, user_id):
    db = get_db()
    items = []
    for d in db.resumes.find({"user_id": user_id}).sort("created_at", -1).limit(50):
        analysis = db.analyses.find_one(
            {"resume_id": str(d["_id"]), "user_id": user_id},
            {"_id": 1, "score": 1},
            sort=[("created_at", -1)],
        )
        items.append(
            {
                "_id": str(d["_id"]),
                "filename": d["filename"],
                "created_at": d["created_at"].isoformat(),
                "analysis_id": str(analysis["_id"]) if analysis else None,
                "score": analysis.get("score") if analysis else None,
            }
        )
    return JsonResponse({"resumes": items})


@csrf_exempt
@require_POST
@login_required
def analyze(request, resume_id, user_id):
    if not ObjectId.is_valid(resume_id):
        return error("Invalid resume id", 400)
    db = get_db()
    resume = db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": user_id})
    if not resume:
        return error("Resume not found", 404)
    result = analyze_text(resume["raw_text"])
    inserted = db.analyses.insert_one(
        {"user_id": user_id, "resume_id": resume_id, "created_at": datetime.now(timezone.utc), **result}
    )
    return JsonResponse({"analysis_id": str(inserted.inserted_id), "analysis": result})


@require_GET
@login_required
def get_analysis(request, analysis_id, user_id):
    if not ObjectId.is_valid(analysis_id):
        return error("Invalid analysis id", 400)
    doc = get_db().analyses.find_one({"_id": ObjectId(analysis_id), "user_id": user_id})
    if not doc:
        return error("Analysis not found", 404)
    doc["_id"] = str(doc["_id"])
    doc.pop("user_id", None)
    doc["created_at"] = doc["created_at"].isoformat()
    return JsonResponse(doc)


@csrf_exempt
@require_POST
@login_required
def match(request, user_id):
    data = read_json(request)
    if data is None:
        return error("Invalid JSON body", 400)
    analysis_id = str(data.get("analysis_id", ""))
    job_description = str(data.get("job_description", "")).strip()
    if not ObjectId.is_valid(analysis_id):
        return error("Invalid analysis id", 400)
    if not (10 <= len(job_description) <= 20000):
        return error("Job description must be between 10 and 20000 characters", 422)

    db = get_db()
    analysis = db.analyses.find_one({"_id": ObjectId(analysis_id), "user_id": user_id})
    if not analysis:
        return error("Resume analysis not found", 404)

    resume_skills = set(analysis.get("skills", {}).get("all_skills", []))
    jd_skills = find_skills(job_description)
    matching = sorted(resume_skills & jd_skills)
    missing = sorted(jd_skills - resume_skills)
    score = round(100 * len(matching) / max(1, len(jd_skills))) if jd_skills else 0
    improvements = [f"Build practical experience with {s}." for s in missing[:8]]
    if not jd_skills:
        improvements = [
            "The job description contains no recognized skills. Compare its responsibilities "
            "manually and add role-specific keywords."
        ]
    result = {
        "match_percentage": score,
        "matching_skills": matching,
        "missing_skills": missing,
        "alignment_summary": (
            f"Your resume matches {len(matching)} of {len(jd_skills)} recognized skills in this "
            "job description. This is a keyword-based estimate, not a hiring prediction."
        ),
        "suggested_improvements": improvements,
    }
    return JsonResponse({"success": True, "analysis_id": analysis_id, "match_result": result})
