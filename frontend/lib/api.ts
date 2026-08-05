import type {
  JobDescriptionSummary,
  JobDescriptionDetail,
  MatchResponse,
  OptimizedResume,
  ResumeDetail,
  ResumeSummary,
  UploadResponse,
} from "./types";

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status = 500) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError("SimplePod could not reach the processing service.");
  }

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : null;
  if (!response.ok) {
    throw new ApiError(
      data?.detail || data?.message || "The request could not be completed.",
      response.status,
    );
  }
  return data as T;
}

export function uploadFile(
  path: "/add_resume" | "/add_job_description",
  file: File,
  onProgress?: (progress: number) => void,
) {
  return new Promise<UploadResponse>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}${path}`);
    xhr.responseType = "json";
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable)
        onProgress?.(Math.round((event.loaded / event.total) * 90));
    };
    xhr.onload = () => {
      const data = xhr.response || {};
      if (xhr.status >= 200 && xhr.status < 300) {
        onProgress?.(100);
        resolve(data as UploadResponse);
      } else {
        reject(
          new ApiError(
            data.detail || data.message || "Upload failed.",
            xhr.status,
          ),
        );
      }
    };
    xhr.onerror = () =>
      reject(
        new ApiError("Upload failed. Check your connection and try again."),
      );
    const formData = new FormData();
    formData.append("file", file);
    xhr.send(formData);
  });
}

export const api = {
  getResumes: () => request<ResumeSummary[]>("/resumes"),
  getJds: () => request<JobDescriptionSummary[]>("/jds"),
  getJd: (id: number) =>
    request<JobDescriptionDetail>(`/job_description/${id}`),
  getResume: (id: number) => request<ResumeDetail>(`/resume/${id}`),
  deleteResume: (id: number) =>
    request<{ message: string }>(`/resume/${id}`, { method: "DELETE" }),
  optimizeResume: (resumeId: number, jobDescriptionId: number) =>
    request<OptimizedResume>("/optimize_resume", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        resume_id: resumeId,
        job_descrption_id: jobDescriptionId,
      }),
    }),
  matchResumes: (jobDescriptionId: number, topK: number) =>
    request<MatchResponse>("/jd_resume_match", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        job_descrption_id: jobDescriptionId,
        top_k: topK,
      }),
    }),
};

export function downloadUrl(
  resumeId: number,
  jobDescriptionId: number,
  format: "pdf" | "docx",
) {
  return `${API_URL}/optimize_resume/${resumeId}/${jobDescriptionId}/${format}`;
}
