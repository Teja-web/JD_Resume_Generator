"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowUpDown, FileCheck2, Plus, ExternalLink } from "lucide-react";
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
import { FileDropzone, FileMeta } from "@/components/file-dropzone";
import { PageHeader } from "@/components/page-header";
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
import { Progress } from "@/components/ui/progress";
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
import type { JobDescriptionDetail, JobDescriptionSummary } from "@/lib/types";
import { formatDate } from "@/lib/utils";

export default function JobDescriptionsPage() {
  const [jds, setJds] = useState<JobDescriptionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [addOpen, setAddOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [detail, setDetail] = useState<JobDescriptionDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  async function loadJds() {
    try {
      setJds(await api.getJds());
      setError("");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load job descriptions.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadJds();
  }, []);

  async function addJobDescription() {
    if (!file) return;
    setUploading(true);
    setProgress(0);
    try {
      await uploadFile("/add_job_description", file, setProgress);
      await loadJds();
      setFile(null);
      setAddOpen(false);
      toast.success("Job description added");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function openJobDescription(id: number) {
    setDetailLoading(true);
    try {
      setDetail(await api.getJd(id));
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not load job description",
      );
    } finally {
      setDetailLoading(false);
    }
  }

  const visibleJds = useMemo(
    () =>
      jds.filter((jd) =>
        jd.file_name.toLowerCase().includes(query.toLowerCase()),
      ),
    [jds, query],
  );

  return (
    <div className="page-wrap">
      <PageHeader
        eyebrow="Role library"
        title="Job descriptions"
        description="Browse and manage every role brief in your library."
      />
      <div className="flex items-center py-4">
        <Input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Filter job descriptions..."
          className="max-w-sm"
        />
        <Button size="lg" className="ml-auto text-[10px]! text-black" onClick={() => setAddOpen(true)}>
          <Plus />
          Add job description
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
        <JobDescriptionTable data={visibleJds} onOpen={openJobDescription} />
      )}

      <Dialog open={addOpen} onOpenChange={setAddOpen}>
        <DialogContent className="sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>Add job description</DialogTitle>
            <DialogDescription>
              Upload one PDF or DOCX role brief.
            </DialogDescription>
          </DialogHeader>
          <FileDropzone
            onFiles={(files) => {
              setFile(files[0] || null);
              setProgress(0);
            }}
            onError={(message) => toast.error(message)}
            label="Drop a job description here"
          />
          {file && (
            <div className="border bg-muted/30 p-3">
              <FileMeta file={file} />
            </div>
          )}
          {uploading && (
            <Progress value={progress} aria-label="Upload progress" />
          )}
          <DialogFooter showCloseButton>
            <Button onClick={addJobDescription} disabled={!file || uploading}>
              {uploading ? "Processing..." : "Upload"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog
        open={detailLoading || Boolean(detail)}
        onOpenChange={(open) => {
          if (!open) setDetail(null);
        }}
      >
        <DialogContent className="w-[min(94vw,64rem)] gap-0 overflow-hidden p-0 sm:max-w-4xl">
          <DialogHeader className="border-b px-5 py-4 pr-12">
            <DialogTitle>{detail?.file_name || "Job description"}</DialogTitle>
            <DialogDescription>
              {detail
                ? `Added ${formatDate(detail.created_at)}`
                : "Loading file..."}
            </DialogDescription>
          </DialogHeader>
          {detailLoading ? (
            <Skeleton className="m-5 h-72 w-[calc(100%-2.5rem)]" />
          ) : detail ? (
            <div className="max-h-[70vh] overflow-y-auto bg-muted/30 p-5">
              <article className="mx-auto max-w-3xl bg-background p-6 text-sm leading-7 shadow-sm whitespace-pre-wrap">
                {detail.jd_text || "No extracted content available."}
              </article>
            </div>
          ) : null}
          <DialogFooter className="border-t px-5 py-3" showCloseButton />
        </DialogContent>
      </Dialog>
    </div>
  );
}

function SortableHeader({
  column,
  label,
}: {
  column: Column<JobDescriptionSummary, unknown>;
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

function JobDescriptionTable({
  data,
  onOpen,
}: {
  data: JobDescriptionSummary[];
  onOpen: (id: number) => void;
}) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const columns = useMemo<ColumnDef<JobDescriptionSummary>[]>(
    () => [
      {
        accessorKey: "file_name",
        header: ({ column }) => (
          <SortableHeader column={column} label="Title" />
        ),
        cell: ({ row }) => (
          <div className="flex min-w-64 items-center gap-2 whitespace-nowrap">
            <FileCheck2 className="size-4 text-muted-foreground" />
            <Button
              variant="link"
              className="h-auto p-0 font-medium"
              onClick={() => onOpen(row.original.id)}
            >
              {row.original.file_name}
            </Button>
          </div>
        ),
      },
      {
        accessorKey: "created_at",
        header: ({ column }) => (
          <SortableHeader column={column} label="Added" />
        ),
        cell: ({ row }) => formatDate(row.original.created_at),
      },
      {
        id: "actions",
        header: () => <span className="sr-only">Actions</span>,
        enableSorting: false,
        cell: ({ row }) => (
          <div className="flex justify-end text-black">
            <Button asChild size="sm">
              <Link href={`/matcher?jd=${row.original.id}&run=true`}>
                Find candidates
                <ExternalLink className="ml-1 size-4" />
              </Link>
            </Button>
          </div>
        ),
      },
    ],
    [onOpen],
  );
  const table = useReactTable({
    data,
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
                  <TableCell key={cell.id} className="whitespace-nowrap">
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
                No job descriptions found.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </Card>
  );
}
