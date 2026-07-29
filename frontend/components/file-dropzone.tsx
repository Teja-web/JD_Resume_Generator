"use client";
import { FileUp, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { formatBytes } from "@/lib/utils";

const accepted = [".pdf", ".docx"];
export function FileDropzone({ multiple = false, maxFiles = 1, onFiles, onError, label = "Drop files here" }: { multiple?: boolean; maxFiles?: number; onFiles: (files: File[]) => void; onError?: (message: string) => void; label?: string }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  function process(files: File[]) {
    const invalid = files.find((file) => !accepted.includes(`.${file.name.split(".").pop()?.toLowerCase()}`));
    if (invalid) { onError?.(`${invalid.name} is not a PDF or DOCX file.`); return; }
    if (files.length > maxFiles) { onError?.(`Choose no more than ${maxFiles} file${maxFiles === 1 ? "" : "s"}.`); }
    onFiles(files.slice(0, maxFiles));
  }
  return <div className={`dropzone ${dragging ? "dropzone-active" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); process(Array.from(event.dataTransfer.files)); }} onClick={() => inputRef.current?.click()} onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") inputRef.current?.click(); }} role="button" tabIndex={0} aria-label={label}><input ref={inputRef} type="file" className="sr-only" accept=".pdf,.docx" multiple={multiple} onChange={(event) => { process(Array.from(event.target.files || [])); event.target.value = ""; }} /><span className="dropzone-icon"><UploadCloud className="h-5 w-5" /></span><strong>{label}</strong><span className="text-sm text-muted-foreground">PDF or DOCX · {multiple ? `up to ${maxFiles} files` : "one file"}</span><span className="mt-1 flex items-center gap-1.5 text-xs text-muted-foreground"><FileUp className="h-3 w-3" />Drag, click, or press Enter</span></div>;
}

export function FileMeta({ file }: { file: File }) { return <div className="flex items-center gap-3"><span className="file-icon">{file.name.toLowerCase().endsWith(".pdf") ? "PDF" : "DOC"}</span><div className="min-w-0"><p className="truncate text-sm font-semibold">{file.name}</p><p className="text-xs text-muted-foreground">{formatBytes(file.size)}</p></div></div>; }
