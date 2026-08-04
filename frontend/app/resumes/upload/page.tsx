"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowUpDown, FileText, Plus } from "lucide-react";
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
import { HarvardResumeDialog } from "@/components/harvard-resume";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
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
      <HarvardResumeDialog resume={resumeDetail} loading={detailLoading} onOpenChange={(open) => { if (!open) setResumeDetail(null); }} />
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
