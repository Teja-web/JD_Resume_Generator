export type UploadStatus = "queued" | "uploading" | "processing" | "success" | "error";
export type UploadItem = { id: string; file: File; status: UploadStatus; progress: number; error?: string; recordId?: number };
