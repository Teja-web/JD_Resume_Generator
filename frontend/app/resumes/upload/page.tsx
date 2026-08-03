"use client";

import {
  type ReactNode,
  type RefObject,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { ArrowUpDown, FileDown, FileText, Plus } from "lucide-react";
import {
  type Column,
  type ColumnDef,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  type SortingState,
  useReactTable,
} from "@tanstack/react-table";
import { toast } from "sonner";
import { FileDropzone } from "@/components/file-dropzone";
import { PageHeader } from "@/components/page-header";
import { UploadStatus } from "@/components/upload-status";
import { HarvardResume as HarvardResumeView } from "@/components/harvard-resume";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { api, uploadFile } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { ResumeDetail, ResumeSummary } from "@/lib/types";
import type { UploadItem } from "@/lib/upload-types";

function makeItem(file: File): UploadItem {
  return {
    id: `${file.name}-${file.size}-${file.lastModified}`,
    file,
    status: "queued",
    progress: 0,
  };
}

export default function ResumesPage() {
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [candidateFilter, setCandidateFilter] = useState<{
    id: number;
    name: string;
  } | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [items, setItems] = useState<UploadItem[]>([]);
  const [uploading, setUploading] = useState(false);
  const [resumeDetail, setResumeDetail] = useState<ResumeDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const resumePreviewRef = useRef<HTMLElement>(null);

  async function loadResumes() {
    try {
      setResumes(await api.getResumes());
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load resumes.");
    } finally {
      setLoading(false);
    }
  }

  async function openResume(id: number) {
    setDetailLoading(true);
    try {
      setResumeDetail(await api.getResume(id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not load resume");
    } finally {
      setDetailLoading(false);
    }
  }

  async function downloadResumePdf() {
    if (!resumePreviewRef.current || !resumeDetail) return;
    try {
      const [{ default: html2canvas }, { jsPDF }] = await Promise.all([
        import("html2canvas"),
        import("jspdf"),
      ]);
      const canvas = await html2canvas(resumePreviewRef.current, {
        scale: 2,
        backgroundColor: "#ffffff",
        useCORS: true,
      });
      const pdf = new jsPDF({
        unit: "mm",
        format: "a4",
        orientation: "portrait",
      });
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
      pdf.save(`${resumeDetail.file_name.replace(/\.[^.]+$/, "")}-harvard.pdf`);
    } catch {
      toast.error("Could not generate PDF");
    }
  }

  useEffect(() => {
    void loadResumes();
  }, []);

  function addFiles(files: File[]) {
    setItems((current) =>
      [...current, ...files.map(makeItem)]
        .filter(
          (item, index, list) =>
            list.findIndex((candidate) => candidate.id === item.id) === index,
        )
        .slice(0, 5),
    );
  }

  function update(id: string, patch: Partial<UploadItem>) {
    setItems((current) =>
      current.map((item) => (item.id === id ? { ...item, ...patch } : item)),
    );
  }

  async function uploadItem(item: UploadItem) {
    update(item.id, { status: "uploading", progress: 0, error: undefined });
    try {
      const result = await uploadFile("/add_resume", item.file, (progress) =>
        update(item.id, {
          progress,
          status: progress >= 90 ? "processing" : "uploading",
        }),
      );
      update(item.id, {
        status: "success",
        progress: 100,
        recordId: result.resume_id,
      });
      return true;
    } catch (err) {
      update(item.id, {
        status: "error",
        progress: 0,
        error: err instanceof Error ? err.message : "Upload failed",
      });
      return false;
    }
  }

  async function uploadAll() {
    if (!items.length) return;
    setUploading(true);
    const results = await Promise.all(
      items.filter((item) => item.status !== "success").map(uploadItem),
    );
    setUploading(false);
    await loadResumes();
    if (results.every(Boolean)) {
      toast.success("Resume library updated");
      setItems([]);
      setDialogOpen(false);
    } else toast.error("Some resumes could not be uploaded");
  }

  const visibleResumes = useMemo(
    () =>
      resumes.filter(
        (resume) =>
          (!candidateFilter || resume.user_id === candidateFilter.id) &&
          (resume.file_name.toLowerCase().includes(query.toLowerCase()) ||
            (resume.name || "").toLowerCase().includes(query.toLowerCase()) ||
            resume.skills.some((skill) =>
              skill.toLowerCase().includes(query.toLowerCase()),
            )),
      ),
    [resumes, query, candidateFilter],
  );

  return (
    <div className="page-wrap">
      <PageHeader
        eyebrow="Resume library"
        title="Resumes"
        description="Browse every resume currently stored in your talent library."
      />
      <div className="flex items-center py-4">
        <Input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Filter resumes..."
          className="max-w-sm"
        />
        {candidateFilter && (
          <Button
            variant="ghost"
            className="ml-2"
            size="lg"
            onClick={() => setCandidateFilter(null)}
          >
            Candidate: {candidateFilter.name} ×
          </Button>
        )}
        <Button
          size="lg"
          className="ml-auto"
          onClick={() => setDialogOpen(true)}
        >
          <Plus />
          Add resume
        </Button>
      </div>
      {loading ? (
        <Skeleton className="h-72 w-full" />
      ) : error ? (
        <Card>
          <CardContent className="py-10 text-center text-destructive">
            {error}
          </CardContent>
        </Card>
      ) : (
        <ResumeDataTable
          resumes={visibleResumes}
          onCandidateFilter={(id, name) => setCandidateFilter({ id, name })}
          onResumeView={openResume}
        />
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>Add resumes</DialogTitle>
            <DialogDescription>
              Upload up to five PDF or DOCX files.
            </DialogDescription>
          </DialogHeader>
          <FileDropzone
            multiple
            maxFiles={5}
            onFiles={addFiles}
            onError={(message) => toast.error(message)}
            label="Drop your resumes here"
          />
          {items.length > 0 && (
            <div className="max-h-64 space-y-2 overflow-y-auto">
              {items.map((item) => (
                <UploadStatus
                  key={item.id}
                  item={item}
                  onRetry={() => uploadItem(item)}
                  onRemove={() =>
                    setItems((current) =>
                      current.filter((candidate) => candidate.id !== item.id),
                    )
                  }
                />
              ))}
            </div>
          )}
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => setItems([])}
              disabled={!items.length || uploading}
            >
              Clear
            </Button>
            <Button onClick={uploadAll} disabled={!items.length || uploading}>
              {uploading ? "Processing..." : "Upload resumes"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
      <Dialog
        open={detailLoading || Boolean(resumeDetail)}
        onOpenChange={(open) => {
          if (!open) setResumeDetail(null);
        }}
      >
        <DialogContent className="w-[min(94vw,72rem)] gap-0 overflow-hidden p-0 sm:max-w-5xl">
          <DialogHeader className="border-b px-5 py-4 pr-12">
            <DialogTitle>{resumeDetail?.name || "Resume preview"}</DialogTitle>
            <DialogDescription>
              {resumeDetail
                ? `${resumeDetail.skills.length} skills · ${resumeDetail.years_of_experience ?? 0} years experience`
                : "Loading resume..."}
            </DialogDescription>
          </DialogHeader>
          {detailLoading ? (
            <Skeleton className="m-5 h-72 w-[calc(100%-2.5rem)]" />
          ) : resumeDetail ? (
            <HarvardResumeView
              resume={resumeDetail}
              contentRef={resumePreviewRef}
            />
          ) : null}
          <DialogFooter
            className="border-t bg-background px-5 py-3"
            showCloseButton
          >
            <Button onClick={downloadResumePdf} disabled={!resumeDetail}>
              <FileDown />
              Download PDF
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function SortableHeader({
  column,
  label,
}: {
  column: Column<ResumeSummary, unknown>;
  label: string;
}) {
  return (
    <Button
      variant="ghost"
      size="sm"
      className="-ml-2"
      onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
    >
      {label}
      <ArrowUpDown />
    </Button>
  );
}

const HARVARD_HEADINGS = [
  "professional summary",
  "summary",
  "skills",
  "work experience",
  "experience",
  "projects",
  "education",
];

function resumeSections(text: string) {
  const sections: Record<string, string[]> = { header: [] };
  let current = "header";
  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    const heading = HARVARD_HEADINGS.find(
      (item) => item === line.toLowerCase().replace(/:$/, ""),
    );
    if (heading) {
      current = heading;
      sections[current] ??= [];
    } else sections[current].push(line);
  }
  return sections;
}

function HarvardSection({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section>
      <h3 className="mb-2 border-b border-black pb-0.5 text-[11px] font-bold tracking-[0.12em]">
        {title}
      </h3>
      {children}
    </section>
  );
}

function HarvardResume({
  resume,
  contentRef,
}: {
  resume: ResumeDetail;
  contentRef: RefObject<HTMLElement>;
}) {
  const sections = resumeSections(resume.resume_text || "");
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
            <HarvardSection title="EDUCATION">
              <div className="space-y-1">
                {education.map((line) => (
                  <p key={line}>{line}</p>
                ))}
              </div>
            </HarvardSection>
          )}
          {experience.length > 0 && (
            <HarvardSection title="EXPERIENCE">
              <div className="space-y-3">
                {experience.map((line) => {
                  const [heading, ...taskParts] = line.split(":");
                  const tasks = taskParts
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
            </HarvardSection>
          )}
          {projects.length > 0 && (
            <HarvardSection title="PROJECTS">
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
            </HarvardSection>
          )}
          {summary.length > 0 && (
            <HarvardSection title="SUMMARY">
              <p>{summary.join(" ")}</p>
            </HarvardSection>
          )}
          <HarvardSection title="SKILLS">
            <p>
              {resume.skills.length
                ? resume.skills.join(" • ")
                : (sections.skills || []).join(" ") || "Not provided"}
            </p>
          </HarvardSection>
          {!education.length &&
            !experience.length &&
            !projects.length &&
            !summary.length && (
              <HarvardSection title="PROFILE">
                <p className="whitespace-pre-wrap">
                  {resume.resume_text || "No extracted resume text available."}
                </p>
              </HarvardSection>
            )}
        </div>
      </article>
    </div>
  );
}

function ResumeDataTable({
  resumes,
  onCandidateFilter,
  onResumeView,
}: {
  resumes: ResumeSummary[];
  onCandidateFilter: (id: number, name: string) => void;
  onResumeView: (id: number) => void;
}) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const columns = useMemo<ColumnDef<ResumeSummary>[]>(
    () => [
      {
        accessorKey: "file_name",
        header: ({ column }) => (
          <SortableHeader column={column} label="Resume" />
        ),
        cell: ({ row }) => (
          <div className="flex min-w-48 items-center gap-2 whitespace-nowrap">
            <FileText className="size-4 text-muted-foreground" />
            <Button
              variant="link"
              className="h-auto p-0 font-medium"
              onClick={() => onResumeView(row.original.id)}
            >
              {row.original.file_name}
            </Button>
          </div>
        ),
      },
      {
        accessorKey: "years_of_experience",
        header: ({ column }) => (
          <SortableHeader column={column} label="Experience" />
        ),
        cell: ({ row }) => `${row.original.years_of_experience ?? 0} years`,
      },
      {
        accessorFn: (resume) => resume.skills.length,
        id: "skills",
        header: ({ column }) => (
          <SortableHeader column={column} label="Skills" />
        ),
        cell: ({ row }) => (
          <div className="flex w-max flex-nowrap gap-1 whitespace-nowrap">
            {row.original.skills.slice(0, 3).map((skill) => (
              <Badge key={skill} variant="outline">
                {skill}
              </Badge>
            ))}
            {row.original.skills.length > 3 && (
              <Badge variant="secondary">
                +{row.original.skills.length - 3}
              </Badge>
            )}
          </div>
        ),
      },
      {
        accessorKey: "name",
        header: ({ column }) => (
          <SortableHeader column={column} label="Candidate" />
        ),
        cell: ({ row }) =>
          row.original.name && row.original.user_id ? (
            <Button
              variant="link"
              className="h-auto p-0"
              onClick={() =>
                onCandidateFilter(row.original.user_id!, row.original.name!)
              }
            >
              {row.original.name}
            </Button>
          ) : (
            "Unknown candidate"
          ),
      },
      {
        accessorKey: "created_at",
        header: ({ column }) => (
          <SortableHeader column={column} label="Added" />
        ),
        cell: ({ row }) => formatDate(row.original.created_at),
      },
    ],
    [onCandidateFilter, onResumeView],
  );
  const table = useReactTable({
    data: resumes,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });
  return (
    <Card className="py-0">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((group) => (
            <TableRow key={group.id}>
              {group.headers.map((header) => (
                <TableHead key={header.id} className="whitespace-nowrap">
                  {header.isPlaceholder
                    ? null
                    : flexRender(
                        header.column.columnDef.header,
                        header.getContext(),
                      )}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.length ? (
            table.getRowModel().rows.map((row) => (
              <TableRow key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <TableCell
                    key={cell.id}
                    className="max-w-80 whitespace-nowrap"
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ))
          ) : (
            <TableRow>
              <TableCell
                colSpan={columns.length}
                className="h-32 text-center text-muted-foreground"
              >
                No resumes found.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </Card>
  );
}
