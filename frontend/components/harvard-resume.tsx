"use client";

import { type ReactNode, type RefObject, useRef } from "react";
import { FileDown } from "lucide-react";
import { toast } from "sonner";
import type { ResumeDetail } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";

const HEADINGS = ["professional summary", "summary", "skills", "technical skills", "work experience", "experience", "projects", "education"];

function sectionsFrom(text: string) {
  const sections: Record<string, string[]> = { header: [] };
  let current = "header";
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    const heading = HEADINGS.find((item) => item === line.toLowerCase().replace(/:$/, ""));
    if (heading) {
      current = heading;
      sections[current] ??= [];
    } else sections[current].push(line);
  }
  return sections;
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h3 className="mb-1 border-b border-black pb-0.5 text-[11px] font-bold uppercase tracking-[0.04em]">{title}</h3>
      {children}
    </section>
  );
}

function ResumeItem({ line }: { line: string }) {
  const [itemHeading, ...bodyParts] = line.split(":");
  const body = bodyParts.join(":").trim();
  const match = itemHeading.match(/^(.*?)\s+[\u2014\u2013-]\s+(.*?)(?:\s+\(([^)]+)\))?$/);
  const title = match?.[1]?.trim() || itemHeading.trim();
  const subtitle = match?.[2]?.trim();
  const date = match?.[3]?.trim();
  const bullets = body.split(/;|(?<=\.)\s+(?=[A-Z])/).map((item) => item.trim()).filter(Boolean);

  return (
    <div className="break-inside-avoid">
      <div className="grid grid-cols-[1fr_auto] gap-x-6">
        <p className="font-bold">{title}</p>
        {date && <p className="text-right italic">{date}</p>}
        {subtitle && <p className="col-start-1 text-[11px] italic">{subtitle}</p>}
      </div>
      {bullets.length > 0 && (
        <ul className="mt-1 list-disc space-y-0.5 pl-5">
          {bullets.map((item) => <li key={item}>{item.replace(/[.;]+$/, "")}</li>)}
        </ul>
      )}
    </div>
  );
}

function ProjectItem({ line }: { line: string }) {
  const match = line.match(/^(.*?)\s+[\u2014\u2013-]\s+(.+)$/);
  if (!match) return <ResumeItem line={line} />;
  const bullets = match[2].split(/;|(?<=\.)\s+(?=[A-Z])/).map((item) => item.trim()).filter(Boolean);
  return (
    <div className="break-inside-avoid">
      <p className="font-bold">{match[1].trim()}</p>
      <ul className="mt-1 list-disc space-y-0.5 pl-5">
        {bullets.map((item) => <li key={item}>{item.replace(/[.;]+$/, "")}</li>)}
      </ul>
    </div>
  );
}

function HarvardResume({ resume, contentRef }: { resume: ResumeDetail; contentRef?: RefObject<HTMLElement> }) {
  const sections = sectionsFrom(resume.resume_text || "");
  const header = sections.header || [];
  const summary = sections["professional summary"] || sections.summary || [];
  const experience = sections["work experience"] || sections.experience || [];
  const projects = sections.projects || [];
  const education = sections.education || [];
  const skills = sections["technical skills"] || sections.skills || [];

  return (
    <div className="max-h-[65vh] overflow-y-auto bg-muted/30 p-3 sm:p-6">
      <article ref={contentRef} className="mx-auto min-h-[60rem] max-w-[52rem] bg-white px-8 py-9 font-serif text-[12px] leading-[1.3] text-black shadow-sm sm:px-12">
        <header className="mb-5 text-center">
          <h2 className="text-2xl font-bold uppercase tracking-wide">{resume.name || header[0] || "Candidate"}</h2>
          {resume.title && <p className="mt-1 text-sm font-bold uppercase tracking-wide">{resume.title}</p>}
          {header[1] && <p className="mt-1 text-[11px]">{header[1]}</p>}
        </header>
        <div className="space-y-4">
          {summary.length > 0 && <Section title="SUMMARY"><p>{summary.join(" ")}</p></Section>}
          {experience.length > 0 && <Section title="WORK EXPERIENCE"><div className="space-y-4">{experience.map((line) => <ResumeItem key={line} line={line} />)}</div></Section>}
          <Section title="TECHNICAL SKILLS"><p>{resume.skills.length ? resume.skills.join(" \u2022 ") : skills.join(" ") || "Not provided"}</p></Section>
          {projects.length > 0 && <Section title="PROJECTS"><div className="space-y-3">{projects.map((line) => <ProjectItem key={line} line={line} />)}</div></Section>}
          {education.length > 0 && <Section title="EDUCATION"><div className="space-y-2">{education.map((line) => <ResumeItem key={line} line={line} />)}</div></Section>}
          {!education.length && !experience.length && !projects.length && !summary.length && <Section title="PROFILE"><p className="whitespace-pre-wrap">{resume.resume_text || "No extracted resume text available."}</p></Section>}
        </div>
      </article>
    </div>
  );
}

export function HarvardResumeDialog({
  resume,
  loading = false,
  onOpenChange,
}: {
  resume: ResumeDetail | null;
  loading?: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const contentRef = useRef<HTMLElement>(null);

  async function downloadPdf() {
    if (!contentRef.current || !resume) return;
    try {
      const [{ default: html2canvas }, { jsPDF }] = await Promise.all([
        import("html2canvas"),
        import("jspdf"),
      ]);
      const canvas = await html2canvas(contentRef.current, { scale: 2, backgroundColor: "#ffffff", useCORS: true });
      const pdf = new jsPDF({ unit: "mm", format: "a4", orientation: "portrait" });
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const imageHeight = (canvas.height * pageWidth) / canvas.width;
      const image = canvas.toDataURL("image/png");
      let offset = 0;
      pdf.addImage(image, "PNG", 0, offset, pageWidth, imageHeight);
      while (imageHeight + offset > pageHeight) {
        offset -= pageHeight;
        pdf.addPage();
        pdf.addImage(image, "PNG", 0, offset, pageWidth, imageHeight);
      }
      pdf.save(`${resume.file_name.replace(/\.[^.]+$/, "")}-harvard.pdf`);
    } catch {
      toast.error("Could not generate PDF");
    }
  }

  return (
    <Dialog open={loading || Boolean(resume)} onOpenChange={onOpenChange}>
      <DialogContent className="w-[min(94vw,72rem)] gap-0 overflow-hidden p-0 sm:max-w-5xl">
        <DialogHeader className="border-b px-5 py-4 pr-12">
          <DialogTitle>{resume?.name || "Resume preview"}</DialogTitle>
          <DialogDescription>
            {resume ? `${resume.skills.length} skills · ${resume.years_of_experience ?? 0} years experience` : "Loading resume..."}
          </DialogDescription>
        </DialogHeader>
        {loading ? <Skeleton className="m-5 h-72 w-[calc(100%-2.5rem)]" /> : resume ? <HarvardResume resume={resume} contentRef={contentRef} /> : null}
        <DialogFooter className="border-t bg-background px-5 py-3" showCloseButton>
          <Button onClick={downloadPdf} disabled={!resume}><FileDown />Download PDF</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
