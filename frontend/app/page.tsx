"use client";

import { FormEvent, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type UploadResult = { message: string; resume_id?: number; jd_id?: number };

export default function Home() {
  const [resume, setResume] = useState<File | null>(null);
  const [jobDescription, setJobDescription] = useState<File | null>(null);
  const [resumeId, setResumeId] = useState<number | null>(null);
  const [jdId, setJdId] = useState<number | null>(null);
  const [result, setResult] = useState<unknown>(null);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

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

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!resume || !jobDescription) {
      setStatus("Choose both a resume and a job description.");
      return;
    }

    setLoading(true);
    setResult(null);
    setStatus("Uploading files...");

    try {
      const resumeResponse = await uploadFile("/add_resume", "file", resume);
      const jdResponse = await uploadFile(
        "/add_job_description",
        "file",
        jobDescription,
      );
      const uploadedResumeId = resumeResponse.resume_id;
      const uploadedJdId = jdResponse.jd_id;

      if (!uploadedResumeId || !uploadedJdId) {
        throw new Error("The backend did not return upload IDs.");
      }

      setResumeId(uploadedResumeId);
      setJdId(uploadedJdId);
      setStatus("Optimizing resume...");

      const response = await fetch(`${API_URL}/optimize_resume`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_id: uploadedResumeId,
          job_descrption_id: uploadedJdId,
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Optimization failed");

      setResult(data);
      setStatus("Done");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="shell">
      <section className="hero">
        <p className="eyebrow">SIMPLEPOD</p>
        <h1>Resume optimizer</h1>
        <p className="subtitle">
          Upload your resume and a job description to generate an ATS-friendly,
          job-specific version.
        </p>
      </section>

      <form className="card form" onSubmit={handleSubmit}>
        <label>
          Resume <span>PDF or DOCX</span>
          <input
            type="file"
            accept=".pdf,.docx"
            onChange={(event) => setResume(event.target.files?.[0] || null)}
          />
          {resume && <small>{resume.name}</small>}
        </label>

        <label>
          Job description <span>PDF or DOCX</span>
          <input
            type="file"
            accept=".pdf,.docx"
            onChange={(event) =>
              setJobDescription(event.target.files?.[0] || null)
            }
          />
          {jobDescription && <small>{jobDescription.name}</small>}
        </label>

        <button type="submit" disabled={loading}>
          {loading ? "Working..." : "Optimize resume"}
        </button>
        {status && <p className="status">{status}</p>}
      </form>

      {(resumeId || jdId) && (
        <p className="ids">Resume #{resumeId} · Job description #{jdId}</p>
      )}

      {result !== null && (
        <section className="card output">
          <div className="output-heading">
            <h2>Optimized resume</h2>
            <button
              type="button"
              className="secondary"
              onClick={() => navigator.clipboard.writeText(JSON.stringify(result, null, 2))}
            >
              Copy JSON
            </button>
          </div>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </section>
      )}
    </main>
  );
}
