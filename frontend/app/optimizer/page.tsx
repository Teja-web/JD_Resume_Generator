"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Check, CheckCircle2, Download, Eye, FileCheck2, FileTextIcon, Loader2, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { HarvardResumeDialog } from "@/components/harvard-resume";
import { PageHeader } from "@/components/page-header";
import { Attachment, AttachmentContent, AttachmentDescription, AttachmentMedia, AttachmentTitle } from "@/components/ui/attachment";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { api, downloadUrl } from "@/lib/api";
import type { JobDescriptionSummary, OptimizedResume, ResumeDetail, ResumeSummary } from "@/lib/types";

type BatchResult = { resume: ResumeSummary; status: "queued" | "running" | "done" | "failed"; output?: OptimizedResume; error?: string };

function harvardPreview(source: ResumeSummary, output: OptimizedResume): ResumeDetail {
  const lines = [
    output.header?.name || source.name || source.file_name,
    [output.header?.address, output.header?.email, output.header?.phone].filter(Boolean).join(" | "),
  ];
  if (output.experience?.length) {
    lines.push("WORK EXPERIENCE");
    for (const role of output.experience) {
      lines.push(`${role.position} - ${role.organization} (${role.start_date} - ${role.end_date}): ${(role.bullets || []).join("; ")}`);
    }
  }
  const skills = [
    ...(output.skills?.technical || []),
    ...(output.skills?.languages || []),
    ...(output.skills?.laboratory || []),
  ];
  if (output.projects?.length) {
    lines.push("PROJECTS");
    for (const project of output.projects) {
      lines.push(`${project.name} - ${[project.description, ...(project.bullets || [])].filter(Boolean).join("; ")}`);
    }
  }
  if (output.education) {
    lines.push("EDUCATION");
    lines.push(`${output.education.degree} - ${output.education.university || output.education.school} (${output.education.graduation_date})`);
  }
  return {
    ...source,
    file_path: "",
    name: source.name || output.header?.name || source.file_name.replace(/\.[^.]+$/, ""),
    title: output.experience?.[0]?.position || null,
    skills,
    resume_text: lines.filter(Boolean).join("\n"),
  };
}

export default function OptimizerPage() {
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [jds, setJds] = useState<JobDescriptionSummary[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [jdId, setJdId] = useState("");
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [results, setResults] = useState<BatchResult[]>([]);
  const [error, setError] = useState("");
  const [preview, setPreview] = useState<ResumeDetail | null>(null);
  const autoRunStarted = useRef(false);

  const runOptimization = useCallback(async (resumeIds: number[], targetJdId: string, availableResumes: ResumeSummary[]) => {
    if (!resumeIds.length || !targetJdId) return;
    const selected = availableResumes.filter((resume) => resumeIds.includes(resume.id)).slice(0, 2);
    if (!selected.length) return;
    setRunning(true);
    setError("");
    setResults(selected.map((resume) => ({ resume, status: "queued" })));
    let failures = 0;
    for (const resume of selected) {
      setResults((current) => current.map((item) => item.resume.id === resume.id ? { ...item, status: "running" } : item));
      try {
        const output = await api.optimizeResume(resume.id, Number(targetJdId));
        setResults((current) => current.map((item) => item.resume.id === resume.id ? { ...item, status: "done", output } : item));
      } catch (err) {
        failures += 1;
        setResults((current) => current.map((item) => item.resume.id === resume.id ? { ...item, status: "failed", error: err instanceof Error ? err.message : "Optimization failed" } : item));
      }
    }
    setRunning(false);
    failures ? toast.error(`${failures} optimization${failures === 1 ? "" : "s"} failed`) : toast.success(`${selected.length} resume${selected.length === 1 ? "" : "s"} optimized`);
  }, []);

  useEffect(() => {
    Promise.all([api.getResumes(), api.getJds()])
      .then(([resumeData, jdData]) => {
        setResumes(resumeData);
        setJds(jdData);
        const params = new URLSearchParams(window.location.search);
        const requestedJd = params.get("jd") || "";
        const requestedIds = (params.get("resumes") || "")
          .split(",")
          .map(Number)
          .filter(Number.isInteger)
          .slice(0, 2);
        if (requestedJd) setJdId(requestedJd);
        if (requestedIds.length) setSelectedIds(requestedIds);
        if (params.get("run") === "true" && requestedJd && requestedIds.length && !autoRunStarted.current) {
          autoRunStarted.current = true;
          void runOptimization(requestedIds, requestedJd, resumeData);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load your library."))
      .finally(() => setLoading(false));
  }, [runOptimization]);

  const selectedJd = useMemo(() => jds.find((jd) => String(jd.id) === jdId), [jds, jdId]);
  const allSelected = resumes.length > 0 && selectedIds.length === resumes.length;

  function toggleResume(id: number) {
    if (running) return;
    setSelectedIds((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
    setResults([]);
  }

  async function optimizeAll() {
    await runOptimization(selectedIds, jdId, resumes);
  }

  return (
    <div className="page-wrap">
      <PageHeader eyebrow="Batch optimizer" title="Optimize your shortlist." description="Select multiple resumes and tailor every one to a single job description." />
      {loading ? <Skeleton className="h-[32rem] w-full" /> : error ? <Card><CardContent className="py-10 text-center text-destructive">{error}</CardContent></Card> : (
        <div className="grid gap-6 xl:grid-cols-[1.15fr_.85fr]">
          <Card>
            <CardHeader className="border-b">
              <div className="flex items-center justify-between gap-4">
                <div><CardTitle>Choose resumes</CardTitle><p className="mt-1 text-sm text-muted-foreground">{selectedIds.length} of {resumes.length} selected</p></div>
                <Button variant="outline" size="sm" disabled={running || !resumes.length} onClick={() => setSelectedIds(allSelected ? [] : resumes.map((resume) => resume.id))}>{allSelected ? "Clear all" : "Select all"}</Button>
              </div>
            </CardHeader>
            <CardContent className="grid max-h-[34rem] gap-2 overflow-y-auto pt-5 sm:grid-cols-2">
              {resumes.length ? resumes.map((resume) => {
                const selected = selectedIds.includes(resume.id);
                return (
                  <button key={resume.id} type="button" onClick={() => toggleResume(resume.id)} className="text-left" aria-pressed={selected}>
                    <Attachment size="sm" className={selected ? "border-primary bg-primary/5 ring-1 ring-primary" : "transition-colors hover:bg-muted/40"}>
                      <AttachmentMedia className={selected ? "bg-primary text-primary-foreground" : ""}>{selected ? <Check /> : <FileTextIcon />}</AttachmentMedia>
                      <AttachmentContent><AttachmentTitle>{resume.name || resume.file_name}</AttachmentTitle><AttachmentDescription>{resume.file_name} · {resume.skills.length} skills</AttachmentDescription></AttachmentContent>
                    </Attachment>
                  </button>
                );
              }) : <p className="col-span-2 py-10 text-center text-sm text-muted-foreground">No resumes are available.</p>}
            </CardContent>
          </Card>

          <div className="space-y-6">
            <Card>
              <CardHeader><CardTitle>Target job description</CardTitle></CardHeader>
              <CardContent className="space-y-4">
                <Select value={jdId} onValueChange={(value) => { setJdId(value); setResults([]); }} disabled={running}>
                  <SelectTrigger className="w-full"><SelectValue placeholder="Select one job description" /></SelectTrigger>
                  <SelectContent>{jds.length ? jds.map((jd) => <SelectItem key={jd.id} value={String(jd.id)}>{jd.file_name}</SelectItem>) : <SelectItem value="empty" disabled>No job descriptions available</SelectItem>}</SelectContent>
                </Select>
                {selectedJd && <Attachment size="sm"><AttachmentMedia><FileCheck2 /></AttachmentMedia><AttachmentContent><AttachmentTitle>{selectedJd.file_name}</AttachmentTitle><AttachmentDescription>Applied to all selected resumes</AttachmentDescription></AttachmentContent></Attachment>}
                <Button size="lg" className="w-full" disabled={running || !selectedIds.length || !jdId} onClick={optimizeAll}>
                  {running ? <><Loader2 className="animate-spin" />Optimizing batch...</> : <><Sparkles />Optimize {selectedIds.length || "selected"} resume{selectedIds.length === 1 ? "" : "s"}</>}
                </Button>
              </CardContent>
            </Card>

            {results.length > 0 && <Card><CardHeader><CardTitle>Batch results</CardTitle></CardHeader><CardContent className="space-y-2">{results.map((item) => (
              <Attachment key={item.resume.id} size="sm">
                <AttachmentMedia className={item.status === "done" ? "bg-emerald-500/10 text-emerald-600" : item.status === "failed" ? "bg-destructive/10 text-destructive" : ""}>{item.status === "running" ? <Loader2 className="animate-spin" /> : item.status === "done" ? <CheckCircle2 /> : <FileTextIcon />}</AttachmentMedia>
                <AttachmentContent><AttachmentTitle>{item.resume.name || item.resume.file_name}</AttachmentTitle><AttachmentDescription>{item.status === "failed" ? item.error : item.status === "done" ? "Optimization complete" : item.status === "running" ? "Optimizing now" : "Waiting"}</AttachmentDescription></AttachmentContent>
                {item.status === "done" && <div className="flex gap-1">{item.output && <Button variant="ghost" size="icon" aria-label="Preview Harvard resume" onClick={() => setPreview(harvardPreview(item.resume, item.output!))}><Eye /></Button>}<Button asChild variant="ghost" size="icon"><a href={downloadUrl(item.resume.id, Number(jdId), "docx")} aria-label="Download DOCX"><Download /></a></Button><Button asChild variant="ghost" size="icon"><a href={downloadUrl(item.resume.id, Number(jdId), "pdf")} aria-label="Download PDF"><FileTextIcon /></a></Button></div>}
              </Attachment>
            ))}</CardContent></Card>}
          </div>
        </div>
      )}
      <HarvardResumeDialog resume={preview} onOpenChange={(open) => { if (!open) setPreview(null); }} />
    </div>
  );
}
