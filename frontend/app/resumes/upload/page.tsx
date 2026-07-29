"use client";
import { useMemo, useState } from "react";
import { CheckCircle2, FileText, Plus, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import { FileDropzone } from "@/components/file-dropzone";
import { ScrollReveal } from "@/components/scroll-reveal";
import { PageHeader } from "@/components/page-header";
import { UploadStatus } from "@/components/upload-status";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { uploadFile } from "@/lib/api";
import type { UploadItem } from "@/lib/upload-types";

function makeItem(file: File): UploadItem { return { id: `${file.name}-${file.size}-${file.lastModified}`, file, status: "queued", progress: 0 }; }

export default function ResumeUploadPage() {
  const [items, setItems] = useState<UploadItem[]>([]);
  const [uploading, setUploading] = useState(false);
  const readyCount = useMemo(() => items.filter((item) => item.status === "success").length, [items]);
  function addFiles(files: File[]) { setItems((current) => { const next = [...current, ...files.map(makeItem)]; return next.filter((item, index, list) => list.findIndex((candidate) => candidate.id === item.id) === index).slice(0, 5); }); }
  function update(id: string, patch: Partial<UploadItem>) { setItems((current) => current.map((item) => item.id === id ? { ...item, ...patch } : item)); }
  async function uploadItem(item: UploadItem) {
    update(item.id, { status: "uploading", progress: 0, error: undefined });
    try {
      const result = await uploadFile("/add_resume", item.file, (progress) => update(item.id, { progress, status: progress >= 90 ? "processing" : "uploading" }));
      update(item.id, { status: "success", progress: 100, recordId: result.resume_id });
    } catch (error) { update(item.id, { status: "error", progress: 0, error: error instanceof Error ? error.message : "Upload failed" }); }
  }
  async function uploadAll() { if (!items.length) return; setUploading(true); await Promise.all(items.filter((item) => item.status !== "success").map(uploadItem)); setUploading(false); toast.success("Resume library updated"); }
  return <div className="page-wrap"><PageHeader eyebrow="Resume library" title="Give your talent pool a sharper memory." description="Upload up to five resumes at once. SimplePod extracts the signal, keeps the original document safe, and makes every profile ready for the next workflow." action="Open matcher" actionHref="/matcher" /><div className="grid gap-6 lg:grid-cols-[1fr_.78fr]"><Card><CardHeader><CardTitle className="flex items-center gap-2"><UploadCloud className="h-5 w-5 text-primary" />Add resumes</CardTitle><p className="text-sm text-muted-foreground">PDF and DOCX files are accepted. Files are processed one at a time by the backend.</p></CardHeader><CardContent><FileDropzone multiple maxFiles={5} onFiles={addFiles} onError={(message) => toast.error(message)} label="Drop your resumes here" /><div className="mt-5 flex flex-wrap items-center justify-between gap-3"><span className="text-xs text-muted-foreground">{items.length}/5 files selected</span><div className="flex gap-2"><Button variant="outline" size="sm" onClick={() => setItems([])} disabled={!items.length || uploading}>Clear all</Button><Button size="sm" onClick={uploadAll} disabled={!items.length || uploading}>{uploading ? "Processing..." : "Process resumes"}</Button></div></div></CardContent></Card><Card className="bg-gradient-to-br from-primary/[.08] to-transparent"><CardHeader><CardTitle className="flex items-center gap-2"><FileText className="h-5 w-5 text-primary" />What happens next?</CardTitle></CardHeader><CardContent><div className="space-y-4 text-sm"><div className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">1</span><p className="text-muted-foreground">Text and structured details are extracted from each document.</p></div><div className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">2</span><p className="text-muted-foreground">PII is masked before the AI analysis layer sees the resume.</p></div><div className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">3</span><p className="text-muted-foreground">The profile becomes available in Optimizer and Matcher.</p></div></div><div className="mt-7 rounded-xl border border-border/70 bg-background/60 p-3 text-xs text-muted-foreground"><CheckCircle2 className="mr-1 inline h-3.5 w-3.5 text-emerald-500" />Your source files stay in your SimplePod library.</div></CardContent></Card></div>{items.length > 0 ? <ScrollReveal><section className="mt-10"><div className="mb-4 flex items-center justify-between"><div><p className="section-label">Upload queue</p><h2 className="mt-1 text-xl font-semibold tracking-tight">Your selected resumes</h2></div><span className="text-sm text-muted-foreground">{readyCount} ready</span></div><div className="space-y-3">{items.map((item) => <UploadStatus key={item.id} item={item} onRetry={() => uploadItem(item)} onRemove={() => setItems((current) => current.filter((candidate) => candidate.id !== item.id))} />)}</div></section></ScrollReveal> : <div className="empty-state mt-10"><div><span className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-secondary"><Plus className="h-5 w-5 text-muted-foreground" /></span><p className="text-sm font-semibold">Your upload queue is empty</p><p className="mt-1 text-xs text-muted-foreground">Add one or more resumes to get started.</p></div></div>}</div>;
}
