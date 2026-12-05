"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import ProtectedRoute from "@/components/ProtectedRoute";
import { api, getErrorMessage } from "@/lib/api";
import type { Analysis } from "@/types/resume";

function AnalysisReport() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<Analysis | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<Analysis>(`/resume/analysis/${params.id}`)
      .then((r) => setData(r.data))
      .catch((e) => setError(getErrorMessage(e)));
  }, [params.id]);

  return (
    <main className="page-shell">
      <Link href="/dashboard" className="text-link">
        ← Back to Dashboard (match with job description)
      </Link>
      {error && <div className="alert">{error}</div>}
      {!data && !error && <p className="muted">Loading analysis…</p>}
      {data && (
        <section className="panel">
          <span className="eyebrow">RESUME REPORT</span>
          <h1>Resume analysis</h1>
          <div className="score-big">
            {data.score}
            <small>/100</small>
          </div>
          <p>{data.summary}</p>
          <div className="stat-grid">
            <div className="stat">
              <strong>{data.word_count}</strong>
              <span>Words</span>
            </div>
            <div className="stat">
              <strong>{data.skills?.all_skills?.length ?? 0}</strong>
              <span>Skills found</span>
            </div>
            <div className="stat">
              <strong>{data.ats_analysis?.is_ats_friendly ? "Yes" : "Review"}</strong>
              <span>ATS friendly</span>
            </div>
          </div>
          <h2>Skills detected</h2>
          <div className="tags">
            {data.skills?.all_skills?.map((s) => (
              <span className="tag" key={s}>
                {s}
              </span>
            ))}
          </div>
          <h2>Suggestions</h2>
          <ul>
            {data.suggestions?.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
          <h2>ATS review</h2>
          {data.ats_analysis?.issues?.length ? (
            <ul>
              {data.ats_analysis.issues.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          ) : (
            <p className="muted small">No major ATS issues detected.</p>
          )}
        </section>
      )}
    </main>
  );
}

export default function AnalysisPage() {
  return (
    <ProtectedRoute>
      <AnalysisReport />
    </ProtectedRoute>
  );
}
