import type { ReactNode, RefObject } from "react";
import type { ResumeDetail } from "@/lib/types";

const HEADINGS = [
  "professional summary",
  "summary",
  "skills",
  "work experience",
  "experience",
  "projects",
  "education",
];

function sectionsFrom(text: string) {
  const sections: Record<string, string[]> = { header: [] };
  let current = "header";
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    const heading = HEADINGS.find(
      (item) => item === line.toLowerCase().replace(/:$/, ""),
    );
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
      <h3 className="mb-2 border-b border-black pb-0.5 text-[11px] font-bold tracking-[0.12em]">
        {title}
      </h3>
      {children}
    </section>
  );
}

export function HarvardResume({
  resume,
  contentRef,
}: {
  resume: ResumeDetail;
  contentRef?: RefObject<HTMLElement>;
}) {
  const sections = sectionsFrom(resume.resume_text || "");
  const header = sections.header || [];
  const summary = sections["professional summary"] || sections.summary || [];
  const experience = sections["work experience"] || sections.experience || [];
  const projects = sections.projects || [];
  const education = sections.education || [];
  return (
    <div className="max-h-[65vh] overflow-y-auto bg-muted/30 p-3 sm:p-6">
      <article
        ref={contentRef}
        className="mx-auto min-h-[60rem] max-w-[52rem] bg-white px-8 py-9 font-serif text-[12px] leading-[1.35] text-black shadow-sm sm:px-12"
      >
        <header className="mb-5 text-center">
          <h2 className="text-xl font-bold uppercase tracking-wide">
            {resume.name || header[0] || "Candidate"}
          </h2>
          {header[1] && <p className="mt-1">{header[1]}</p>}
        </header>
        <div className="space-y-4">
          {education.length > 0 && (
            <Section title="EDUCATION">
              <div className="space-y-1">
                {education.map((line) => (
                  <p key={line}>{line}</p>
                ))}
              </div>
            </Section>
          )}
          {experience.length > 0 && (
            <Section title="EXPERIENCE">
              <div className="space-y-3">
                {experience.map((line) => {
                  const [heading, ...parts] = line.split(":");
                  const tasks = parts
                    .join(":")
                    .split(";")
                    .map((task) => task.trim())
                    .filter(Boolean);
                  return (
                    <div key={line}>
                      <p className="font-bold">{heading}</p>
                      {tasks.length > 0 && (
                        <ul className="mt-1 list-disc space-y-0.5 pl-5">
                          {tasks.map((task) => (
                            <li key={task}>{task.replace(/[.;]+$/, "")}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  );
                })}
              </div>
            </Section>
          )}
          {projects.length > 0 && (
            <Section title="PROJECTS">
              <div className="space-y-2">
                {projects.map((line) => {
                  const [name, ...description] = line.split(/\s+[—–-]\s+/);
                  return (
                    <div key={line}>
                      <span className="font-bold">{name}</span>
                      {description.length > 0 && (
                        <span> — {description.join(" — ")}</span>
                      )}
                    </div>
                  );
                })}
              </div>
            </Section>
          )}
          {summary.length > 0 && (
            <Section title="SUMMARY">
              <p>{summary.join(" ")}</p>
            </Section>
          )}
          <Section title="SKILLS">
            <p>
              {resume.skills.length
                ? resume.skills.join(" • ")
                : (sections.skills || []).join(" ") || "Not provided"}
            </p>
          </Section>
          {!education.length &&
            !experience.length &&
            !projects.length &&
            !summary.length && (
              <Section title="PROFILE">
                <p className="whitespace-pre-wrap">
                  {resume.resume_text || "No extracted resume text available."}
                </p>
              </Section>
            )}
        </div>
      </article>
    </div>
  );
}
