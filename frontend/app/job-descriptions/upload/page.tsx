"use client";
import { useState } from "react";
import { ArrowRight, BriefcaseBusiness, CheckCircle2, FileCheck2, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";
import { FileDropzone, FileMeta } from "@/components/file-dropzone";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { uploadFile } from "@/lib/api";

export default function JobDescriptionUploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState<"idle" | "uploading" | "processing" | "success" | "error">("idle");
  const [recordId, setRecordId] = useState<number>();
  const [error, setError] = useState("");
  async function process() {
    if (!file) { toast.error("Choose a job description first."); return; }
    setError(""); setStatus("uploading"); setProgress(0);
    try { const result = await uploadFile("/add_job_description", file, (value) => { setProgress(value); setStatus(value >= 90 ? "processing" : "uploading"); }); setRecordId(result.jd_id); setProgress(100); setStatus("success"); toast.success("Job description added to your library"); } catch (err) { setStatus("error"); setProgress(0); setError(err instanceof Error ? err.message : "Upload failed"); toast.error("Could not add job description"); }
  }
  return <div className="page-wrap"><PageHeader eyebrow="Role library" title="Start with the role, then find the signal." description="Add a job description to create a focused brief for resume optimization and skill-based matching." action="Go to optimizer" actionHref="/optimizer" /><div className="grid gap-6 lg:grid-cols-[1fr_.78fr]"><Card><CardHeader><CardTitle className="flex items-center gap-2"><BriefcaseBusiness className="h-5 w-5 text-primary" />Add a job description</CardTitle><p className="text-sm text-muted-foreground">One role brief per upload. You can keep multiple roles in your library.</p></CardHeader><CardContent><FileDropzone onFiles={(files) => { setFile(files[0] || null); setStatus("idle"); setProgress(0); setRecordId(undefined); }} onError={(message) => toast.error(message)} label="Drop a job description here" />{file && <div className="mt-4 rounded-xl border border-border bg-muted/30 p-3"><FileMeta file={file} /></div>}{status !== "idle" && status !== "error" && <div className="mt-5"><div className="mb-2 flex justify-between text-xs text-muted-foreground"><span>{status === "success" ? "Ready in your library" : status === "processing" ? "Extracting role requirements" : "Uploading securely"}</span><span>{progress}%</span></div><Progress value={progress} aria-label="Job description upload progress" /></div>}{error && <p className="mt-4 text-sm text-rose-500">{error}</p>}<div className="mt-6 flex justify-end"><Button onClick={process} disabled={!file || status === "uploading" || status === "processing"}>{status === "success" ? "Add another role" : "Process job description"}<ArrowRight className="h-4 w-4" /></Button></div>{status === "success" && <div className="mt-5 flex items-center gap-2 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3 text-sm text-emerald-700 dark:text-emerald-300"><CheckCircle2 className="h-4 w-4" />Stored successfully{recordId ? ` · Role #${recordId}` : ""}</div>}</CardContent></Card><Card className="bg-gradient-to-br from-violet-500/[.09] to-transparent"><CardHeader><CardTitle className="flex items-center gap-2"><FileCheck2 className="h-5 w-5 text-violet-500" />Make the brief useful</CardTitle></CardHeader><CardContent><p className="text-sm leading-6 text-muted-foreground">A clear role description gives SimplePod the context it needs to highlight relevant skills and identify the right candidates.</p><div className="mt-6 space-y-3 text-sm"><div className="flex gap-3"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" /><span className="text-muted-foreground">Required skills are extracted from the role text.</span></div><div className="flex gap-3"><CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" /><span className="text-muted-foreground">Use it again across multiple optimization runs.</span></div></div><Button asChild variant="outline" className="mt-7 w-full"><Link href="/matcher">View candidate matcher <ArrowRight className="h-4 w-4" /></Link></Button></CardContent></Card></div></div>;
}
