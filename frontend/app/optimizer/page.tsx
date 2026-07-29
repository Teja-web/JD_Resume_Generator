"use client";
import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FileDropzone, FileMeta } from "@/components/file-dropzone";
import { ScrollReveal } from "@/components/scroll-reveal";
import { PageHeader } from "@/components/page-header";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { api, downloadUrl, uploadFile } from "@/lib/api";
import type { JobDescriptionSummary, OptimizedResume, ResumeSummary } from "@/lib/types";
import { Check, FileDown, FileText, Loader2, LockKeyhole, Sparkles, WandSparkles } from "lucide-react";
import { toast } from "sonner";

const stages = ["Parsing source material", "Masking personal information", "Optimizing for the role", "Preparing export files"];

export default function OptimizerPage() {
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [jds, setJds] = useState<JobDescriptionSummary[]>([]);
  const [resumeId, setResumeId] = useState("");
  const [jdId, setJdId] = useState("");
  const [newResume, setNewResume] = useState<File | null>(null);
  const [newJd, setNewJd] = useState<File | null>(null);
  const [loadingLibrary, setLoadingLibrary] = useState(true);
  const [running, setRunning] = useState(false);
  const [stage, setStage] = useState(-1);
  const [result, setResult] = useState<OptimizedResume | null>(null);
  const [resultIds, setResultIds] = useState({ resumeId: 0, jdId: 0 });
  const [error, setError] = useState("");

  useEffect(() => { Promise.all([api.getResumes(), api.getJds()]).then(([resumeData, jdData]) => { setResumes(resumeData); setJds(jdData); }).catch((err) => setError(err instanceof Error ? err.message : "Could not load your library.")).finally(() => setLoadingLibrary(false)); }, []);

  async function resolveSource(file: File | null, current: string, path: "/add_resume" | "/add_job_description") {
    if (!file) return Number(current);
    const uploaded = await uploadFile(path, file);
    if (path === "/add_resume" && uploaded.resume_id) { setResumeId(String(uploaded.resume_id)); return uploaded.resume_id; }
    if (path === "/add_job_description" && uploaded.jd_id) { setJdId(String(uploaded.jd_id)); return uploaded.jd_id; }
    throw new Error("The service did not return a record ID.");
  }

  async function optimize() {
    setError(""); setResult(null);
    if (!resumeId && !newResume) { setError("Choose a resume or upload a new one."); return; }
    if (!jdId && !newJd) { setError("Choose a job description or upload a new one."); return; }
    setRunning(true); setStage(0);
    let interval: ReturnType<typeof setInterval> | undefined;
    try {
      const rId = await resolveSource(newResume, resumeId, "/add_resume");
      setStage(1);
      const jId = await resolveSource(newJd, jdId, "/add_job_description");
      setStage(2);
      interval = setInterval(() => setStage((current) => Math.min(current + 1, stages.length - 1)), 950);
      const optimized = await api.optimizeResume(rId, jId);
      if (interval) clearInterval(interval);
      setStage(3); setResultIds({ resumeId: rId, jdId: jId }); setResult(optimized); setNewResume(null); setNewJd(null); toast.success("Resume optimized for the selected role");
    } catch (err) { if (interval) clearInterval(interval); setStage(-1); setError(err instanceof Error ? err.message : "Optimization failed"); toast.error("Could not optimize this resume"); }
    finally { setRunning(false); }
  }

  const selectedResume = useMemo(() => resumes.find((resume) => String(resume.id) === resumeId), [resumes, resumeId]);
  const selectedJd = useMemo(() => jds.find((jd) => String(jd.id) === jdId), [jds, jdId]);
  const keywords = result ? [...(result.skills?.technical ?? []), ...(result.skills?.languages ?? []), ...(result.skills?.laboratory ?? [])].filter(Boolean) : [];
  return <div className="page-wrap"><PageHeader eyebrow="Resume optimizer" title="Make the right resume feel inevitable." description="Choose a stored resume and role brief, then let SimplePod shape a focused, export-ready version around the opportunity." action="Add a resume" actionHref="/resumes/upload" /><div className="grid gap-6 lg:grid-cols-[.82fr_1.18fr]"><Card className="h-fit"><CardHeader><CardTitle className="flex items-center gap-2"><WandSparkles className="h-5 w-5 text-primary" />Set your context</CardTitle><p className="text-sm text-muted-foreground">Use your library or bring in fresh documents for this run.</p></CardHeader><CardContent className="space-y-6">{loadingLibrary ? <div className="space-y-3"><Skeleton className="h-11 w-full" /><Skeleton className="h-11 w-full" /></div> : <><div className="space-y-2"><label className="text-sm font-medium">Resume</label><Select value={resumeId} onValueChange={(value) => { setResumeId(value); setNewResume(null); }}><SelectTrigger><SelectValue placeholder="Select a stored resume" /></SelectTrigger><SelectContent>{resumes.length ? resumes.map((resume) => <SelectItem key={resume.id} value={String(resume.id)}>{resume.file_name}</SelectItem>) : <SelectItem value="empty" disabled>No stored resumes yet</SelectItem>}</SelectContent></Select>{selectedResume && <p className="text-xs text-muted-foreground">{selectedResume.skills.length} extracted skills · {selectedResume.years_of_experience ?? 0} years experience</p>}</div><div className="relative flex items-center gap-3"><div className="h-px flex-1 bg-border" /><span className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">or upload new</span><div className="h-px flex-1 bg-border" /></div><FileDropzone onFiles={(files) => { setNewResume(files[0] || null); setResumeId(""); }} onError={setError} label="Drop a new resume" />{newResume && <div className="rounded-xl border border-border bg-muted/30 p-3"><FileMeta file={newResume} /></div>}<div className="space-y-2"><label className="text-sm font-medium">Job description</label><Select value={jdId} onValueChange={(value) => { setJdId(value); setNewJd(null); }}><SelectTrigger><SelectValue placeholder="Select a stored job description" /></SelectTrigger><SelectContent>{jds.length ? jds.map((jd) => <SelectItem key={jd.id} value={String(jd.id)}>{jd.file_name}</SelectItem>) : <SelectItem value="empty" disabled>No stored job descriptions yet</SelectItem>}</SelectContent></Select>{selectedJd && <p className="text-xs text-muted-foreground">Added {new Intl.DateTimeFormat("en", { month: "short", day: "numeric" }).format(new Date(selectedJd.created_at))}</p>}</div><FileDropzone onFiles={(files) => { setNewJd(files[0] || null); setJdId(""); }} onError={setError} label="Drop a new job description" />{newJd && <div className="rounded-xl border border-border bg-muted/30 p-3"><FileMeta file={newJd} /></div>}</>}<Button className="w-full" size="lg" onClick={optimize} disabled={running || loadingLibrary}>{running ? <><Loader2 className="h-4 w-4 animate-spin" />Working through your resume...</> : <><Sparkles className="h-4 w-4" />Optimize resume</>}</Button>{error && <p className="text-sm text-rose-500">{error}</p>}</CardContent></Card><div className="space-y-6"><Card className="overflow-hidden"><CardHeader className="border-b border-border/60 bg-muted/20"><div className="flex items-center justify-between gap-4"><div><p className="section-label">AI workflow</p><CardTitle className="mt-2">A transparent path to a better document</CardTitle></div><LockKeyhole className="h-5 w-5 text-muted-foreground" /></div></CardHeader><CardContent className="pt-6"><div className="grid gap-3 sm:grid-cols-2">{stages.map((label, index) => { const done = stage > index || stage === stages.length - 1 && !running; const active = running && stage === index; return <motion.div key={label} animate={{ opacity: stage >= index ? 1 : .45, y: active ? -2 : 0 }} className="flex items-center gap-3 rounded-xl border border-border/70 p-3"><span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs ${done ? "bg-emerald-500/15 text-emerald-600" : active ? "bg-primary/15 text-primary" : "bg-secondary text-muted-foreground"}`}>{done ? <Check className="h-4 w-4" /> : active ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : index + 1}</span><span className="text-xs font-medium">{label}</span></motion.div>; })}</div></CardContent></Card>{result ? <ScrollReveal><ResultView result={result} keywords={keywords} resumeId={resultIds.resumeId} jdId={resultIds.jdId} /></ScrollReveal> : <div className="empty-state"><div><span className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-primary/10 text-primary"><FileText className="h-5 w-5" /></span><p className="text-sm font-semibold">Your optimized resume will appear here</p><p className="mt-1 max-w-xs text-xs leading-5 text-muted-foreground">Choose your context on the left to generate a structured, role-aware result.</p></div></div>}</div></div></div>;
}

function ResultView({ result, keywords, resumeId, jdId }: { result: OptimizedResume; keywords: string[]; resumeId: number; jdId: number }) {
  const header = result.header ?? {};
  const education = { school: "", university: "", degree: "", graduation_date: "", coursework: [] as string[], ...result.education };
  const experience = result.experience ?? [];
  const projects = result.projects ?? [];
  return <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-5"><Card className="overflow-hidden"><CardHeader className="bg-gradient-to-br from-primary/[.1] to-transparent"><div className="flex flex-wrap items-start justify-between gap-4"><div><Badge className="mb-3">Optimization complete</Badge><CardTitle className="text-2xl">{header.name || "Optimized candidate profile"}</CardTitle><p className="mt-1 text-sm text-muted-foreground">{header.email || "Role-aligned resume output"}</p></div><div className="flex gap-2"><Button asChild variant="outline" size="sm"><a href={downloadUrl(resumeId, jdId, "docx")} download><FileDown className="h-4 w-4" />DOCX</a></Button><Button asChild size="sm"><a href={downloadUrl(resumeId, jdId, "pdf")} download><FileDown className="h-4 w-4" />PDF</a></Button></div></div></CardHeader><CardContent className="pt-5"><p className="section-label">Signal surfaced</p><div className="mt-3 flex flex-wrap gap-2">{keywords.length ? keywords.map((keyword) => <Badge key={keyword} variant="outline">{keyword}</Badge>) : <span className="text-sm text-muted-foreground">No keyword data returned.</span>}</div></CardContent></Card><Card><CardContent className="pt-2"><Accordion type="multiple" defaultValue={["education", "experience", "projects"]}><AccordionItem value="education"><AccordionTrigger>Education</AccordionTrigger><AccordionContent><div className="grid gap-3 sm:grid-cols-2"><Detail label="Degree" value={education.degree} /><Detail label="Institution" value={education.university || education.school} /><Detail label="Graduation" value={education.graduation_date} /><Detail label="Coursework" value={(education.coursework ?? []).join(", ")} /></div></AccordionContent></AccordionItem><AccordionItem value="experience"><AccordionTrigger>Experience · {experience.length} roles</AccordionTrigger><AccordionContent><div className="space-y-4">{experience.length ? experience.map((role, index) => <div key={`${role.organization}-${index}`}><div className="flex flex-wrap justify-between gap-2"><span className="font-semibold text-foreground">{role.position || "Experience"}</span><span className="text-xs text-muted-foreground">{role.organization} · {role.start_date} — {role.end_date}</span></div><ul className="mt-2 space-y-1 pl-4 text-sm leading-6"><>{(role.bullets ?? []).map((bullet) => <li key={bullet} className="list-disc">{bullet}</li>)}</></ul></div>) : <span>No experience details returned.</span>}</div></AccordionContent></AccordionItem><AccordionItem value="projects"><AccordionTrigger>Projects · {projects.length}</AccordionTrigger><AccordionContent><div className="space-y-4">{projects.length ? projects.map((project, index) => <div key={`${project.name}-${index}`}><p className="font-semibold text-foreground">{project.name}</p><p className="mt-1 text-sm">{project.description}</p><ul className="mt-2 space-y-1 pl-4 text-sm leading-6">{(project.bullets ?? []).map((bullet) => <li key={bullet} className="list-disc">{bullet}</li>)}</ul></div>) : <span>No project details returned.</span>}</div></AccordionContent></AccordionItem></Accordion></CardContent></Card></motion.div>;
}

function Detail({ label, value }: { label: string; value?: string }) { return <div><p className="text-xs text-muted-foreground">{label}</p><p className="mt-1 text-sm font-medium text-foreground">{value || "Not provided"}</p></div>; }
