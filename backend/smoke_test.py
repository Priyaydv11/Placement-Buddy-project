"""End-to-end smoke test for the running backend (stdlib only).

Usage:  python smoke_test.py [base_url]      (default http://127.0.0.1:8000)
Start MongoDB and `python manage.py runserver 8000` first.
"""
import json
import sys
import uuid
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
API = BASE + "/api/v1"
failures = []


def call(method, url, body=None, token=None, headers=None):
    h = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, bytes):
            data = body
        else:
            data = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
    if token:
        h["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw[:200].decode(errors="replace")}
    except urllib.error.URLError as e:
        print(f"\nCannot reach {url}: {e.reason}\nIs `python manage.py runserver 8000` running?")
        sys.exit(2)


def multipart(field, filename, content: bytes):
    boundary = "----pb" + uuid.uuid4().hex
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
        "Content-Type: text/plain\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def check(name, cond, extra=""):
    print(("PASS  " if cond else "FAIL  ") + name + (f"   {extra}" if not cond else ""))
    if not cond:
        failures.append(name)


RESUME = b"""Jane Doe  jane@example.com
Summary: Software engineer with strong problem solving and teamwork.
Education: B.Tech Computer Science, ABC University
Experience: Internship at Acme building REST APIs in Python and Django with MongoDB and Docker.
Projects: Placement tracker using React, TypeScript, Next.js, Git and GitHub. Used SQL and pandas for data analysis.
Skills: Python, Django, React, MongoDB, Docker, Git, HTML, CSS, communication, leadership.
Certifications: AWS Cloud Practitioner. Achievements: Won college hackathon, improved API speed by 40 percent.
Led a team of four students, wrote documentation, and presented project demos to faculty and industry mentors.
""" * 2

s, r = call("GET", BASE + "/health")
check("health: MongoDB connected", s == 200 and r.get("database") == "connected", f"{s} {r}")
if s != 200:
    print("\nMongoDB is not reachable. Start it first (docker compose up -d mongodb).")
    sys.exit(2)

email = f"smoke_{uuid.uuid4().hex[:8]}@example.com"
s, r = call("POST", API + "/auth/register", {"username": "Smoke Test", "email": email, "password": "password123"})
check("register -> 201", s == 201, f"{s} {r}")
s, r = call("POST", API + "/auth/register", {"username": "Smoke Test", "email": email, "password": "password123"})
check("duplicate register -> 409", s == 409, f"{s} {r}")
s, r = call("POST", API + "/auth/register", {"username": "x", "email": "bad", "password": "1"})
check("invalid register -> 422", s == 422, f"{s} {r}")
s, r = call("POST", API + "/auth/login", {"email": email, "password": "wrong-password"})
check("wrong password -> 401", s == 401, f"{s} {r}")
s, r = call("POST", API + "/auth/login", {"email": email, "password": "password123"})
token = r.get("access_token")
check("login -> token", s == 200 and bool(token), f"{s} {r}")

s, r = call("GET", API + "/resume/my")
check("no token -> 401", s == 401, f"{s} {r}")

body, hdr = multipart("file", "resume.txt", RESUME)
s, r = call("POST", API + "/resume/upload", body, token, hdr)
check("upload resume -> 200", s == 200 and "resume_id" in r, f"{s} {r}")
resume_id = r.get("resume_id", "")
body, hdr = multipart("file", "evil.exe", b"MZ....")
s, r = call("POST", API + "/resume/upload", body, token, hdr)
check("bad file type -> 400", s == 400, f"{s} {r}")

s, r = call("GET", API + "/resume/my", token=token)
check("list resumes", s == 200 and len(r.get("resumes", [])) == 1, f"{s} {r}")

s, r = call("POST", API + f"/resume/analyze/{resume_id}", b"", token)
analysis_id = r.get("analysis_id", "")
a = r.get("analysis", {})
check("analyze -> score + skills", s == 200 and "python" in a.get("skills", {}).get("all_skills", []), f"{s} {r}")
s, r = call("POST", API + "/resume/analyze/not-an-id", b"", token)
check("analyze invalid id -> 400", s == 400, f"{s} {r}")

s, r = call("GET", API + f"/resume/analysis/{analysis_id}", token=token)
check("get analysis", s == 200 and r.get("_id") == analysis_id, f"{s} {r}")

jd = "We need a developer with Python, Django, AWS, Kubernetes-free setups, Docker and strong communication skills."
s, r = call("POST", API + "/resume/match", {"analysis_id": analysis_id, "job_description": jd}, token)
m = r.get("match_result", {})
check("match -> percentage + missing skills", s == 200 and "match_percentage" in m and "missing_skills" in m, f"{s} {r}")
s, r = call("POST", API + "/resume/match", {"analysis_id": analysis_id, "job_description": "short"}, token)
check("short job description -> 422", s == 422, f"{s} {r}")

print()
if failures:
    print(f"{len(failures)} check(s) FAILED: {failures}")
    sys.exit(1)
print("ALL CHECKS PASSED")
