"use client";

import { FormEvent, useState } from "react";
import { Progress } from "../components/ui/progress";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const MAX_RESUMES = 5;

type UploadResult = { message: string; resume_id?: number; jd_id?: number };
type RowStatus = "waiting" | "uploading" | "optimizing" | "ready" | "error";

type ResumeRow = {
  fileName: string;
  status: RowStatus;
  progress: number;
  docxUrl?: string;
  pdfUrl?: string;
  error?: string;
};

type MatchingResume = {
  id: number;
  file_name: string;
  match: string;
  matched_skills: number;
  skills: string[];
};

type MatchResponse = {
  job_descrption_id: number;
  required_skills: string[];
  threshold: number;
  matching_resumes: MatchingResume[];
};

const statusLabel: Record<RowStatus, string> = {
  waiting: "Waiting",
  uploading: "Uploading",
  optimizing: "Optimizing against JD",
  ready: "Ready to download",
  error: "Failed",
};

export default function Home() {
  const [resumes, setResumes] = useState<File[]>([]);
  const [jobDescription, setJobDescription] = useState<File | null>(null);
  const [rows, setRows] = useState<ResumeRow[]>([]);
  const [overallProgress, setOverallProgress] = useState(0);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [showMatcher, setShowMatcher] = useState(false);
  const [matchJobDescription, setMatchJobDescription] = useState<File | null>(null);
  const [matchResults, setMatchResults] = useState<MatchResponse | null>(null);
  const [matchProgress, setMatchProgress] = useState(0);
  const [matchStatus, setMatchStatus] = useState("");
  const [matchLoading, setMatchLoading] = useState(false);

  async function uploadFile(path: string, field: string, file: File) {
    const formData = new FormData();
    formData.append(field, file);

    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      body: formData,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || data.message || "Upload failed");
    return data as UploadResult;
  }

  function updateRow(index: number, update: Partial<ResumeRow>) {
    setRows((current) =>
      current.map((row, rowIndex) =>
        rowIndex === index ? { ...row, ...update } : row,
      ),
    );
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (resumes.length === 0 || !jobDescription) {
      setStatus("Choose at least one resume and a job description.");
      return;
    }

    setLoading(true);
    setOverallProgress(0);
    setRows(
      resumes.map((file) => ({
        fileName: file.name,
        status: "waiting",
        progress: 0,
      })),
    );

    try {
      setStatus("Uploading job description...");
      const jdResponse = await uploadFile(
        "/add_job_description",
        "file",
        jobDescription,
      );
      if (!jdResponse.jd_id) {
        throw new Error("The backend did not return a job description ID.");
      }
      setOverallProgress(10);

      for (let index = 0; index < resumes.length; index += 1) {
        const file = resumes[index];
        const completionBefore = 10 + (index / resumes.length) * 90;
        const completionAfter = 10 + ((index + 1) / resumes.length) * 90;

        try {
          setStatus(`Uploading resume ${index + 1} of ${resumes.length}...`);
          updateRow(index, { status: "uploading", progress: 20 });
          const resumeResponse = await uploadFile("/add_resume", "file", file);
          if (!resumeResponse.resume_id) {
            throw new Error("The backend did not return a resume ID.");
          }
          setOverallProgress(Math.round(completionBefore + 25));

          setStatus(`Optimizing resume ${index + 1} of ${resumes.length}...`);
          updateRow(index, { status: "optimizing", progress: 60 });
          const response = await fetch(`${API_URL}/optimize_resume`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              resume_id: resumeResponse.resume_id,
              job_descrption_id: jdResponse.jd_id,
            }),
          });
          const data = await response.json();
          if (!response.ok) throw new Error(data.detail || "Optimization failed");

          updateRow(index, {
            status: "ready",
            progress: 100,
            docxUrl: `${API_URL}/optimize_resume/${resumeResponse.resume_id}/${jdResponse.jd_id}/docx`,
            pdfUrl: `${API_URL}/optimize_resume/${resumeResponse.resume_id}/${jdResponse.jd_id}/pdf`,
          });
          setOverallProgress(Math.round(completionAfter));
        } catch (error) {
          updateRow(index, {
            status: "error",
            progress: 100,
            error: error instanceof Error ? error.message : "Processing failed",
          });
          setOverallProgress(Math.round(completionAfter));
        }
      }

      setOverallProgress(100);
      setStatus("Processing complete");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function handleJDResumeMatch() {
    if (!matchJobDescription) {
      setMatchStatus("Choose a job description first.");
      return;
    }

    setMatchLoading(true);
    setMatchResults(null);
    setMatchProgress(10);

    try {
      setMatchStatus("Uploading job description...");
      const jdResponse = await uploadFile(
        "/add_job_description",
        "file",
        matchJobDescription,
      );
      if (!jdResponse.jd_id) {
        throw new Error("The backend did not return a job description ID.");
      }

      setMatchStatus("Comparing JD skills with stored resumes...");
      setMatchProgress(60);
      const response = await fetch(`${API_URL}/jd_resume_match`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_descrption_id: jdResponse.jd_id }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "JD matching failed");

      setMatchResults(data as MatchResponse);
      setMatchProgress(100);
      setMatchStatus(
        `${data.matching_resumes.length} matching resume${
          data.matching_resumes.length === 1 ? "" : "s"
        } found.`,
      );
    } catch (error) {
      setMatchProgress(0);
      setMatchStatus(error instanceof Error ? error.message : "JD matching failed");
    } finally {
      setMatchLoading(false);
    }
  }

  return (
    <main className="shell">
      <section className="hero">
        <p className="eyebrow">SIMPLEPOD</p>
        <h1>Resume optimizer</h1>
        <p className="subtitle">
          Upload up to five resumes and align each one to the same job description.
        </p>
        <button
          type="button"
          className="match-trigger"
          onClick={() => setShowMatcher((current) => !current)}
        >
          JD Resume Match
        </button>
      </section>

      {showMatcher && (
        <section className="card match-panel">
          <div className="results-heading">
            <div>
              <h2>JD Resume Match</h2>
              <p className="panel-copy">
                Find stored resumes with at least 3 skills matching the selected JD.
              </p>
            </div>
            <span className="match-rule">Threshold: 3 skills</span>
          </div>

          <label>
            Select job description <span>PDF or DOCX</span>
            <input
              type="file"
              accept=".pdf,.docx"
              onChange={(event) => {
                setMatchJobDescription(event.target.files?.[0] || null);
                setMatchResults(null);
                setMatchStatus("");
              }}
            />
            {matchJobDescription && <small>{matchJobDescription.name}</small>}
          </label>

          <button type="button" onClick={handleJDResumeMatch} disabled={matchLoading}>
            {matchLoading ? "Matching..." : "Run JD Resume Match"}
          </button>

          {matchStatus && <p className="status">{matchStatus}</p>}
          {matchProgress > 0 && (
            <div className="progress-panel">
              <div className="progress-heading">
                <span>Match progress</span>
                <strong>{matchProgress}%</strong>
              </div>
              <Progress value={matchProgress} aria-label="JD matching progress" />
            </div>
          )}

          {matchResults && (
            <div className="match-results">
              <small>
                Required skills: {matchResults.required_skills.join(", ") || "None detected"}
              </small>
              {matchResults.matching_resumes.length === 0 ? (
                <p className="empty-state">No resumes matched at least 3 skills.</p>
              ) : (
                matchResults.matching_resumes.map((resume) => (
                  <div className="match-row" key={resume.id}>
                    <strong>{resume.file_name}</strong>
                    <span>{resume.matched_skills} matched skills</span>
                    <span className="row-status ready">YES</span>
                  </div>
                ))
              )}
            </div>
          )}
        </section>
      )}

      <form className="card form" onSubmit={handleSubmit}>
        <label>
          Resumes <span>Choose up to 5 PDF or DOCX files</span>
          <input
            type="file"
            accept=".pdf,.docx"
            multiple
            onChange={(event) => {
              const selected = Array.from(event.target.files || []);
              if (selected.length > MAX_RESUMES) {
                setStatus(`You can upload a maximum of ${MAX_RESUMES} resumes.`);
              }
              const limited = selected.slice(0, MAX_RESUMES);
              setResumes(limited);
              setRows(
                limited.map((file) => ({
                  fileName: file.name,
                  status: "waiting",
                  progress: 0,
                })),
              );
            }}
          />
          {resumes.length > 0 && (
            <small>{resumes.map((file) => file.name).join(", ")}</small>
          )}
        </label>

        <label>
          Job description <span>PDF or DOCX</span>
          <input
            type="file"
            accept=".pdf,.docx"
            onChange={(event) => setJobDescription(event.target.files?.[0] || null)}
          />
          {jobDescription && <small>{jobDescription.name}</small>}
        </label>

        <button type="submit" disabled={loading}>
          {loading ? "Processing..." : "Optimize resumes"}
        </button>

        {loading || rows.length > 0 ? (
          <div className="progress-panel">
            <div className="progress-heading">
              <span>{status || "Ready"}</span>
              <strong>{overallProgress}%</strong>
            </div>
            <Progress value={overallProgress} aria-label="Overall processing progress" />
          </div>
        ) : null}
      </form>

      {rows.length > 0 && (
        <section className="results" aria-live="polite">
          <div className="results-heading">
            <h2>Processed resumes</h2>
            <span>{rows.filter((row) => row.status === "ready").length} ready</span>
          </div>

          {rows.map((row, index) => (
            <article className="card resume-row" key={`${row.fileName}-${index}`}>
              <div className="resume-row-main">
                <div className="resume-row-title">
                  <strong>{row.fileName}</strong>
                  <span className={`row-status ${row.status}`}>
                    {statusLabel[row.status]}
                  </span>
                </div>
                <Progress value={row.progress} aria-label={`${row.fileName} progress`} />
                {row.error && <small className="error">{row.error}</small>}
              </div>
              <div className="row-actions">
                {row.docxUrl && (
                  <a className="download-button" href={row.docxUrl} download>
                    Download .DOCX
                  </a>
                )}
                {row.pdfUrl && (
                  <a className="download-button" href={row.pdfUrl} download>
                    Download .PDF
                  </a>
                )}
              </div>
            </article>
          ))}
        </section>
      )}
    </main>
  );
}
