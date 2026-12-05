"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { api, getErrorMessage } from "@/lib/api";
import type { Analysis, MatchResult, ResumeItem } from "@/types/resume";

const MAX_UPLOAD_BYTES = 8 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];
const MIN_JD_LENGTH = 10;

const SAMPLE_JDS: { label: string; text: string }[] = [
  {
    label: "Full Stack Developer",
    text: "Full Stack Developer needed with React, Next.js, TypeScript, Node.js, Python, Django, MongoDB, PostgreSQL, Docker, AWS, Git, and strong communication and problem solving skills.",
  },
  {
    label: "Backend Python Engineer",
    text: "Looking for a Backend Engineer experienced in Python, Django, FastAPI, REST APIs, PostgreSQL, MongoDB, Redis, Docker, Kubernetes, CI/CD, Linux, and AWS.",
  },
  {
    label: "Data Analyst",
    text: "Hiring a Data Analyst skilled in Python, SQL, pandas, numpy, Excel, Power BI, Tableau, data analysis, machine learning, and communication skills.",
  },
];

export default function Dashboard() {
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [busy, setBusy] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [analysisId, setAnalysisId] = useState("");
  const [job, setJob] = useState("");
  const [match, setMatch] = useState<MatchResult | null>(null);
  const [matching, setMatching] = useState(false);
  const [matchError, setMatchError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const autoUploadRef = useRef(false);

  const refresh = useCallback(async () => {
    const r = await api.get<{ resumes: ResumeItem[] }>("/resume/my");
    setResumes(r.data.resumes);
    setBusy(false);
    return r.data.resumes;
  }, []);

  const loadSavedAnalysis = useCallback(async (id: string) => {
    setError("");
    setMatchError("");
    try {
      const r = await api.get<Analysis>(`/resume/analysis/${id}`);
      setAnalysis(r.data);
      setAnalysisId(id);
      setMatch(null);
    } catch (e) {
      setError(getErrorMessage(e));
    }
  }, []);

  useEffect(() => {
    refresh()
      .then((items) => {
        const latestAnalyzed = items.find((item) => item.analysis_id);
        if (latestAnalyzed?.analysis_id) {
          return loadSavedAnalysis(latestAnalyzed.analysis_id);
        }
      })
      .catch((e) => {
        setError(getErrorMessage(e));
        setBusy(false);
      });
  }, [refresh, loadSavedAnalysis]);

  const validateFile = (selected: File | null): File | null => {
    setError("");
    setNotice("");
    if (!selected) return null;

    const lower = selected.name.toLowerCase();
    if (!ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext))) {
      if (fileInputRef.current) fileInputRef.current.value = "";
      setError("Please choose a PDF, DOCX, or TXT resume file.");
      return null;
    }
    if (selected.size === 0) {
      if (fileInputRef.current) fileInputRef.current.value = "";
      setError("The selected file is empty.");
      return null;
    }
    if (selected.size > MAX_UPLOAD_BYTES) {
      if (fileInputRef.current) fileInputRef.current.value = "";
      setError("Maximum file size is 8 MB.");
      return null;
    }
    return selected;
  };

  const runAnalysis = async (id: string) => {
    setError("");
    setMatchError("");
    setAnalyzingId(id);
    try {
      const r = await api.post<{ analysis_id: string; analysis: Analysis }>(`/resume/analyze/${id}`);
      setAnalysis(r.data.analysis);
      setAnalysisId(r.data.analysis_id);
      setMatch(null);
      await refresh();
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setAnalyzingId(null);
    }
  };

  const uploadFile = async (targetFile: File) => {
    setUploading(true);
    setError("");
    setNotice("");
    const uploadedName = targetFile.name;
    try {
      const body = new FormData();
      body.append("file", targetFile);
      const uploaded = await api.post<{ resume_id: string }>("/resume/upload", body);
      setFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await refresh();
      if (uploaded.data.resume_id) {
        await runAnalysis(uploaded.data.resume_id);
      }
      setNotice(`Uploaded and analyzed "${uploadedName}".`);
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setUploading(false);
    }
  };

  const handleFileChange = (selected: File | null) => {
    const valid = validateFile(selected);
    setFile(valid);
    if (valid && autoUploadRef.current) {
      autoUploadRef.current = false;
      void uploadFile(valid);
    } else {
      autoUploadRef.current = false;
    }
  };

  const handleUploadButtonClick = () => {
    if (uploading) return;
    if (!file) {
      autoUploadRef.current = true;
      fileInputRef.current?.click();
      return;
    }
    void uploadFile(file);
  };

  const runMatch = async (overrideJob?: string) => {
    const targetJob = (overrideJob ?? job).trim();
    if (!analysisId) {
      setMatchError("Please upload or analyze a resume first.");
      return;
    }
    if (targetJob.length < MIN_JD_LENGTH) {
      setMatchError(
        `Please paste a job description or required skills (at least ${MIN_JD_LENGTH} characters).`,
      );
      return;
    }
    setMatching(true);
    setMatchError("");
    setError("");
    try {
      const r = await api.post<{ match_result: MatchResult }>("/resume/match", {
        analysis_id: analysisId,
        job_description: targetJob,
      });
      setMatch(r.data.match_result);
    } catch (e) {
      setMatchError(getErrorMessage(e));
    } finally {
      setMatching(false);
    }
  };

  const trimmedJobLen = job.trim().length;

  return (
    <main className="page-shell">
      <div className="page-heading">
        <div>
          <span className="eyebrow">YOUR WORKSPACE</span>
          <h1>Dashboard</h1>
          <p className="muted">Upload, analyze and tailor your resume to a job description.</p>
        </div>
        <Link className="button button-secondary" href="/">
          Home
        </Link>
      </div>
      {error && <div className="alert">{error}</div>}
      {notice && (
        <div
          className="alert"
          style={{
            background: "rgba(101, 230, 209, 0.1)",
            borderColor: "rgba(101, 230, 209, 0.35)",
            color: "var(--neon)",
          }}
        >
          {notice}
        </div>
      )}
      <section className="panel">
        <div className="section-title">
          <div>
            <span className="eyebrow">STEP 01</span>
            <h2>Your resume</h2>
          </div>
          <span className="muted">PDF, DOCX or TXT · 8 MB max</span>
        </div>
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            const dropped = validateFile(e.dataTransfer.files?.[0] || null);
            if (dropped) {
              setFile(dropped);
              void uploadFile(dropped);
            }
          }}
          style={{
            border: `1.5px dashed ${dragging ? "var(--neon)" : "var(--line)"}`,
            background: dragging ? "rgba(101, 230, 209, 0.08)" : "rgba(9, 19, 38, 0.65)",
            borderRadius: "12px",
            padding: "18px 20px",
            margin: "18px 0",
          }}
        >
          <div className="upload-row" style={{ margin: 0 }}>
            <div style={{ display: "grid", gap: "8px" }}>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt"
                onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
              />
              <span className="muted small">
                {file
                  ? `Ready to upload: ${file.name} (${Math.max(1, Math.round(file.size / 1024))} KB)`
                  : "Choose a file, drag & drop it here, or click the button to browse."}
              </span>
            </div>
            <button
              type="button"
              className="button"
              disabled={uploading}
              onClick={handleUploadButtonClick}
            >
              {uploading
                ? "Uploading…"
                : file
                  ? "Upload & analyze"
                  : "Choose & upload resume"}
            </button>
          </div>
        </div>
        {busy ? (
          <p className="muted">Loading resumes…</p>
        ) : resumes.length === 0 ? (
          <p className="muted">No resume uploaded yet. Choose a file above to get started.</p>
        ) : (
          <div className="resume-list">
            {resumes.map((r) => (
              <div className="resume-item" key={r._id}>
                <div>
                  <strong>{r.filename}</strong>
                  <p className="muted small">{new Date(r.created_at).toLocaleString()}</p>
                </div>
                <div className="resume-actions">
                  {r.score !== null && <span className="score-chip">{r.score}% score</span>}
                  {r.analysis_id && (
                    <button
                      className="button button-secondary button-small"
                      onClick={() => loadSavedAnalysis(r.analysis_id!)}
                    >
                      View report
                    </button>
                  )}
                  <button
                    className="button button-small"
                    disabled={analyzingId === r._id}
                    onClick={() => runAnalysis(r._id)}
                  >
                    {analyzingId === r._id ? "Analyzing…" : "Analyze resume"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
      {analysis && (
        <section className="panel">
          <div className="section-title">
            <div>
              <span className="eyebrow">STEP 02</span>
              <h2>Resume analysis</h2>
            </div>
            <div className="score-big">
              {analysis.score}
              <small>/100</small>
            </div>
          </div>
          <p className="muted">{analysis.summary}</p>
          <div className="stat-grid">
            <div className="stat">
              <strong>{analysis.word_count}</strong>
              <span>Words</span>
            </div>
            <div className="stat">
              <strong>{analysis.skills.all_skills.length}</strong>
              <span>Skills found</span>
            </div>
            <div className="stat">
              <strong>{analysis.ats_analysis.is_ats_friendly ? "Yes" : "Review"}</strong>
              <span>ATS friendly</span>
            </div>
          </div>
          <h3>Detected skills</h3>
          <div className="tags">
            {analysis.skills.all_skills.length > 0 ? (
              analysis.skills.all_skills.map((s) => (
                <span className="tag" key={s}>
                  {s}
                </span>
              ))
            ) : (
              <p className="muted small">No recognized skills detected yet.</p>
            )}
          </div>
          <div className="two-col">
            <div>
              <h3>Strengths</h3>
              <ul>
                {analysis.strengths.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>
            <div>
              <h3>Suggestions</h3>
              <ul>
                {analysis.suggestions.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>
          </div>
          {analysis.ats_analysis.issues.length > 0 && (
            <>
              <h3>ATS issues to review</h3>
              <ul>
                {analysis.ats_analysis.issues.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
      {analysis && (
        <section className="panel">
          <span className="eyebrow">STEP 03</span>
          <h2>Job description match &amp; missing skills</h2>
          <p className="muted">
            Paste a job description or required skills below (or pick a sample role) to see your match percentage and missing skills.
          </p>
          <div className="tags" style={{ marginTop: "12px" }}>
            {SAMPLE_JDS.map((sample) => (
              <button
                key={sample.label}
                type="button"
                className="button button-secondary button-small"
                disabled={matching}
                onClick={() => {
                  setJob(sample.text);
                  void runMatch(sample.text);
                }}
              >
                Try: {sample.label}
              </button>
            ))}
          </div>
          <textarea
            className="textarea"
            rows={7}
            value={job}
            onChange={(e) => {
              setJob(e.target.value);
              if (matchError) setMatchError("");
            }}
            placeholder="Paste a job description or required skills here (e.g. Python, Django, React, Docker, AWS)…"
          />
          <p className="muted small" style={{ marginTop: "-8px", marginBottom: "14px" }}>
            {trimmedJobLen} characters
            {trimmedJobLen < MIN_JD_LENGTH
              ? ` (enter at least ${MIN_JD_LENGTH} characters)`
              : " · Ready to match"}
          </p>
          {matchError && <div className="alert">{matchError}</div>}
          <button
            type="button"
            className="button"
            disabled={matching}
            onClick={() => void runMatch()}
          >
            {matching ? "Matching…" : "Match with job description"}
          </button>
          {match && (
            <div className="match-result">
              <div className="score-big">
                {match.match_percentage}
                <small>% match</small>
              </div>
              <p>{match.alignment_summary}</p>
              <div className="two-col">
                <div>
                  <h3>Matching skills</h3>
                  <div className="tags">
                    {match.matching_skills.length > 0 ? (
                      match.matching_skills.map((s) => (
                        <span className="tag" key={s}>
                          {s}
                        </span>
                      ))
                    ) : (
                      <p className="muted small">No matching skills found yet.</p>
                    )}
                  </div>
                </div>
                <div>
                  <h3>Missing skills (to build)</h3>
                  <div className="tags">
                    {match.missing_skills.length > 0 ? (
                      match.missing_skills.map((s) => (
                        <span className="tag tag-warn" key={s}>
                          {s}
                        </span>
                      ))
                    ) : (
                      <p className="muted small">
                        None — your resume covers every recognized skill in this job description!
                      </p>
                    )}
                  </div>
                </div>
              </div>
              <h3>Suggested improvements</h3>
              <ul>
                {match.suggested_improvements.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
              <p className="muted small">
                This is a keyword-based estimate and not a hiring prediction.
              </p>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
