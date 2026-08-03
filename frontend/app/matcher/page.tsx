"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  type Column,
  type ColumnDef,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  type SortingState,
  useReactTable,
} from "@tanstack/react-table";
import {
  AlertCircle,
  ArrowUpDown,
  BriefcaseBusiness,
  CheckCircle2,
  ChevronRight,
  FileText,
  Loader2,
  Search,
  Trash2,
  Users,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type {
  DerivedCandidate,
  JobDescriptionSummary,
  MatchResponse,
  ResumeDetail,
  ResumeSummary,
} from "@/lib/types";
import { PageHeader } from "@/components/page-header";
import { HarvardResume } from "@/components/harvard-resume";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function normalize(value: string) {
  return value.toLowerCase().replace(/[._-]/g, " ").replace(/\s+/g, " ").trim();
}
function compareSkills(required: string[], skills: string[]) {
  const normalized = new Set(skills.map(normalize));
  return required.filter(
    (skill) =>
      normalized.has(normalize(skill)) ||
      skills.some(
        (candidate) =>
          normalize(candidate).includes(normalize(skill)) ||
          normalize(skill).includes(normalize(candidate)),
      ),
  );
}

export default function MatcherPage() {
  const [jds, setJds] = useState<JobDescriptionSummary[]>([]);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [jdId, setJdId] = useState("");
  const [response, setResponse] = useState<MatchResponse | null>(null);
  const [candidates, setCandidates] = useState<DerivedCandidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [matching, setMatching] = useState(false);
  const [error, setError] = useState("");
  const [detail, setDetail] = useState<ResumeDetail | null>(null);
  const [profileCandidate, setProfileCandidate] =
    useState<DerivedCandidate | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [query, setQuery] = useState("");
  const autoMatchStarted = useRef(false);

  useEffect(() => {
    Promise.all([api.getJds(), api.getResumes()])
      .then(([jdData, resumeData]) => {
        setJds(jdData);
        setResumes(resumeData);
        const params = new URLSearchParams(window.location.search);
        const requestedJd = params.get("jd");
        if (
          requestedJd &&
          params.get("run") === "true" &&
          !autoMatchStarted.current
        ) {
          autoMatchStarted.current = true;
          setJdId(requestedJd);
          void runMatch(requestedJd);
        }
      })
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "Could not load your library.",
        ),
      )
      .finally(() => setLoading(false));
  }, []);

  async function runMatch(selectedJdId = jdId) {
    if (!selectedJdId) {
      setError("Choose a job description to start matching.");
      return;
    }
    setError("");
    setMatching(true);
    setResponse(null);
    setCandidates([]);
    try {
      const match = await api.matchResumes(Number(selectedJdId));
      const freshResumes = await api.getResumes();
      const required = match.required_skills || [];
      const yesMap = new Map(
        match.matching_resumes.map((candidate) => [candidate.id, candidate]),
      );
      const derived = freshResumes.map((resume) => {
        const matchedSkills = compareSkills(
          required,
          yesMap.get(resume.id)?.skills || resume.skills || [],
        );
        const missingSkills = required.filter(
          (skill) => !matchedSkills.includes(skill),
        );
        const qualified = matchedSkills.length >= match.threshold;
        return {
          ...resume,
          matchedSkills,
          missingSkills,
          matchPercent: required.length
            ? Math.round((matchedSkills.length / required.length) * 100)
            : 0,
          qualified,
        };
      });
      setResponse(match);
      setResumes(freshResumes);
      setCandidates(derived);
      toast.success(
        `Scanned ${freshResumes.length} candidate${freshResumes.length === 1 ? "" : "s"}`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Matching failed");
      toast.error("Could not run candidate match");
    } finally {
      setMatching(false);
    }
  }
  async function viewResume(candidate: DerivedCandidate) {
    setProfileCandidate(candidate);
    setDetailLoading(true);
    try {
      setDetail(await api.getResume(candidate.id));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not load resume");
    } finally {
      setDetailLoading(false);
    }
  }
  async function removeResume(id: number) {
    if (!window.confirm("Remove this resume from your library?")) return;
    try {
      await api.deleteResume(id);
      setResumes((current) => current.filter((resume) => resume.id !== id));
      setCandidates((current) => current.filter((resume) => resume.id !== id));
      toast.success("Resume removed");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not remove resume",
      );
    }
  }
  const visibleCandidates = useMemo(
    () =>
      candidates.filter(
        (candidate) =>
          candidate.file_name.toLowerCase().includes(query.toLowerCase()) ||
          candidate.skills.some((skill) =>
            skill.toLowerCase().includes(query.toLowerCase()),
          ),
      ),
    [candidates, query],
  );
  const qualified = candidates.filter(
    (candidate) => candidate.qualified,
  ).length;
  const average = candidates.length
    ? Math.round(
        candidates.reduce((sum, candidate) => sum + candidate.matchPercent, 0) /
          candidates.length,
      )
    : 0;
  return (
    <div className="page-wrap">
      <PageHeader
        eyebrow="Candidate matcher"
        title="Candidate matcher"
        description="Choose a job description and compare it against every candidate in your resume library."
        action="Add job description"
        actionHref="/job-descriptions/upload"
      />
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Run candidate match</CardTitle>
          <CardDescription>
            Select a role brief to scan your resume library for relevant
            candidates.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3 md:flex-row md:items-end">
          <div className="min-w-0 flex-1 space-y-2">
            <Label htmlFor="role-brief">Role brief</Label>
            {loading ? (
              <Skeleton className="h-8 w-full" />
            ) : (
              <Select value={jdId} onValueChange={setJdId}>
                <SelectTrigger id="role-brief" className="w-full">
                  <SelectValue placeholder="Select a stored job description" />
                </SelectTrigger>
                <SelectContent>
                  {jds.length ? (
                    jds.map((jd) => (
                      <SelectItem key={jd.id} value={String(jd.id)}>
                        {jd.file_name}
                      </SelectItem>
                    ))
                  ) : (
                    <SelectItem value="empty" disabled>
                      No job descriptions yet
                    </SelectItem>
                  )}
                </SelectContent>
              </Select>
            )}
          </div>
          <Button
            onClick={() => runMatch()}
            disabled={matching || loading || !jdId}
          >
            {matching ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Scanning candidates...
              </>
            ) : (
              <>
                <Search className="h-4 w-4" />
                Run match
              </>
            )}
          </Button>
        </CardContent>
        {error && <p className="px-5 pb-5 text-sm text-rose-500">{error}</p>}
      </Card>
      {response && (
        <>
          <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Metric
              icon={Users}
              label="Candidates scanned"
              value={String(candidates.length)}
            />
            <Metric
              icon={CheckCircle2}
              label="Qualified"
              value={String(qualified)}
              accent="success"
            />
            <Metric
              icon={BriefcaseBusiness}
              label="Average match"
              value={`${average}%`}
            />
            <Metric
              icon={Search}
              label="Required skills"
              value={String(response.required_skills.length)}
            />
          </div>
          <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs text-muted-foreground">Candidate results</p>
              <h2 className="font-heading text-lg font-medium">
                {qualified} qualified for this role
              </h2>
            </div>
            <div className="relative w-full sm:w-64">
              <Label htmlFor="candidate-search" className="sr-only">
                Search candidates
              </Label>
              <Search className="pointer-events-none absolute left-2.5 top-1/2 z-10 size-3.5 -translate-y-1/2 text-muted-foreground" />
              <Input
                id="candidate-search"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search candidates"
                className="pl-8"
              />
            </div>
          </div>
          {visibleCandidates.length ? (
            <CandidateDataTable
              candidates={visibleCandidates}
              onView={viewResume}
            />
          ) : (
            <Card className="min-h-56">
              <CardContent className="grid flex-1 place-items-center text-center">
                <div>
                  <XCircle className="mx-auto mb-3 h-7 w-7 text-muted-foreground" />
                  <p className="text-sm font-semibold">
                    No candidate matches this search
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Try a different name or skill.
                  </p>
                </div>
              </CardContent>
            </Card>
          )}
        </>
      )}
      {!response && (
        <Card className="min-h-56">
          <CardContent className="grid flex-1 place-items-center text-center">
            <div>
              <span className="mx-auto mb-3 flex size-9 items-center justify-center bg-muted text-muted-foreground">
                <Search className="h-5 w-5" />
              </span>
              <p className="text-sm font-semibold">Choose a role to begin</p>
              <p className="mt-1 max-w-xs text-xs leading-5 text-muted-foreground">
                SimplePod will compare the role&apos;s required skills with
                every resume in your library.
              </p>
            </div>
          </CardContent>
        </Card>
      )}
      <Dialog
        open={Boolean(detail) || detailLoading}
        onOpenChange={(open) => {
          if (!open) {
            setDetail(null);
            setProfileCandidate(null);
          }
        }}
      >
        <DialogContent className="w-[min(94vw,72rem)] sm:max-w-5xl">
          <DialogHeader>
            <DialogTitle>{detail?.file_name || "Candidate resume"}</DialogTitle>
            <DialogDescription>
              {detail
                ? `${detail.skills.length} skills · ${detail.years_of_experience ?? 0} years experience`
                : "Loading candidate details..."}
            </DialogDescription>
          </DialogHeader>
          {detailLoading ? (
            <Skeleton className="h-36 w-full" />
          ) : detail ? (
            <div className="space-y-4">
              {profileCandidate && (
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <p className="text-muted-foreground">Match</p>
                    <p
                      className={`mt-1 inline-flex px-2 py-1 font-semibold ${matchColor(profileCandidate.matchPercent)}`}
                    >
                      {profileCandidate.matchPercent}%
                    </p>
                  </div>
                  <div>
                    <p className="text-muted-foreground">Experience</p>
                    <p className="mt-1 font-medium">
                      {profileCandidate.years_of_experience ?? 0} years
                    </p>
                  </div>
                  <div className="col-span-2">
                    <p className="mb-2 text-muted-foreground">Skills</p>
                    <div className="flex flex-wrap gap-1">
                      {profileCandidate.skills.map((skill) => (
                        <Badge key={skill} variant="outline">
                          {skill}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              )}
              <HarvardResume resume={detail} />
            </div>
          ) : null}
        </DialogContent>
      </Dialog>
    </div>
  );
}

function Metric({
  icon: Icon,
  label,
  value,
  accent,
}: {
  icon: typeof Users;
  label: string;
  value: string;
  accent?: "success";
}) {
  return (
    <Card size="sm">
      <CardContent className="flex items-center gap-3">
        <span className="flex size-8 items-center justify-center bg-muted">
          <Icon
            className={`size-4 ${accent ? "text-emerald-500" : "text-muted-foreground"}`}
          />
        </span>
        <div>
          <div className="font-heading text-xl font-semibold">{value}</div>
          <p className="text-xs text-muted-foreground">{label}</p>
        </div>
      </CardContent>
    </Card>
  );
}
function CandidateCard({
  candidate,
  index,
  onView,
  onDelete,
}: {
  candidate: DerivedCandidate;
  index: number;
  onView: () => void;
  onDelete: () => void;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
    >
      <Card className="h-full p-5 transition-transform hover:-translate-y-1">
        <div className="flex items-start justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
            <span className="file-icon">
              <FileText className="h-4 w-4" />
            </span>
            <div className="min-w-0">
              <h3 className="truncate text-sm font-semibold">
                {candidate.file_name}
              </h3>
              <p className="mt-1 text-xs text-muted-foreground">
                {candidate.years_of_experience ?? 0} years experience ·{" "}
                {candidate.companies.length} companies
              </p>
            </div>
          </div>
          <Badge variant={candidate.qualified ? "success" : "danger"}>
            {candidate.qualified ? "YES" : "NO"}
          </Badge>
        </div>
        <div className="mt-5 flex items-end justify-between">
          <div>
            <p className="section-label">Skill match</p>
            <p className="mt-1 text-3xl font-semibold tracking-tight">
              {candidate.matchPercent}%
            </p>
          </div>
          <span className="text-xs text-muted-foreground">
            {candidate.matchedSkills.length} of{" "}
            {candidate.matchedSkills.length + candidate.missingSkills.length}{" "}
            skills
          </span>
        </div>
        <Progress
          className="mt-3"
          value={candidate.matchPercent}
          aria-label={`${candidate.file_name} match percentage`}
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <div>
            <p className="mb-2 text-xs font-semibold text-foreground">
              Matched
            </p>
            <div className="flex flex-wrap gap-1.5">
              {candidate.matchedSkills.length ? (
                candidate.matchedSkills.map((skill) => (
                  <Badge key={skill} variant="success">
                    {skill}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-muted-foreground">None yet</span>
              )}
            </div>
          </div>
          <div>
            <p className="mb-2 text-xs font-semibold text-foreground">
              Missing
            </p>
            <div className="flex flex-wrap gap-1.5">
              {candidate.missingSkills.length ? (
                candidate.missingSkills.map((skill) => (
                  <Badge key={skill} variant="outline">
                    {skill}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-emerald-600 dark:text-emerald-400">
                  Full coverage
                </span>
              )}
            </div>
          </div>
        </div>
        <div className="mt-5 flex justify-between border-t border-border/70 pt-3">
          <Button
            variant="ghost"
            size="sm"
            onClick={onDelete}
            className="text-muted-foreground hover:text-rose-500"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Remove
          </Button>
          <Button variant="outline" size="sm" onClick={onView}>
            View resume
            <ChevronRight className="h-3.5 w-3.5" />
          </Button>
        </div>
      </Card>
    </motion.div>
  );
}

function matchColor(percent: number) {
  if (percent <= 25) return "bg-red-500/10 text-red-600 dark:text-red-400";
  if (percent <= 50)
    return "bg-yellow-400/15 text-yellow-700 dark:text-yellow-300";
  if (percent < 80)
    return "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400";
  return "bg-[#ffd700]/15 text-[#9a7400] dark:text-[#ffd700]";
}

function SkillList({ skills, empty }: { skills: string[]; empty: string }) {
  if (!skills.length)
    return <span className="text-muted-foreground">{empty}</span>;
  return (
    <div className="flex w-max flex-nowrap gap-1 whitespace-nowrap">
      {skills.slice(0, 3).map((skill) => (
        <Badge key={skill} variant="outline">
          {skill}
        </Badge>
      ))}
      {skills.length > 3 && (
        <Badge variant="secondary">+{skills.length - 3}</Badge>
      )}
    </div>
  );
}

function CandidateDataTable({
  candidates,
  onView,
}: {
  candidates: DerivedCandidate[];
  onView: (candidate: DerivedCandidate) => void;
}) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "matchPercent", desc: true },
  ]);
  const columns = useMemo<ColumnDef<DerivedCandidate>[]>(
    () => [
      {
        accessorKey: "file_name",
        header: ({ column }) => (
          <SortableHeader column={column} label="Candidate" />
        ),
        cell: ({ row }) => (
          <div className="min-w-40">
            <Button
              variant="link"
              className="h-auto p-0 font-medium"
              onClick={() => onView(row.original)}
            >
              {row.original.name || row.original.file_name}
            </Button>
            <p className="text-muted-foreground">{row.original.file_name}</p>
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
        accessorKey: "matchPercent",
        header: ({ column }) => (
          <SortableHeader column={column} label="Match" />
        ),
        cell: ({ row }) => (
          <span
            className={`inline-flex min-w-14 justify-center px-2 py-1 font-semibold ${matchColor(row.original.matchPercent)}`}
          >
            {row.original.matchPercent}%
          </span>
        ),
      },
      {
        accessorKey: "qualified",
        header: ({ column }) => (
          <SortableHeader column={column} label="Qualified" />
        ),
        cell: ({ row }) => (
          <Badge variant={row.original.qualified ? "success" : "danger"}>
            {row.original.qualified ? "Yes" : "No"}
          </Badge>
        ),
      },
      {
        accessorFn: (candidate) => candidate.matchedSkills.length,
        id: "matched",
        header: ({ column }) => (
          <SortableHeader column={column} label="Matched skills" />
        ),
        cell: ({ row }) => (
          <SkillList skills={row.original.matchedSkills} empty="None" />
        ),
      },
      {
        accessorFn: (candidate) => candidate.missingSkills.length,
        id: "missing",
        header: ({ column }) => (
          <SortableHeader column={column} label="Missing skills" />
        ),
        cell: ({ row }) => (
          <SkillList
            skills={row.original.missingSkills}
            empty="Full coverage"
          />
        ),
      },
      {
        id: "actions",
        header: () => <span className="sr-only">Actions</span>,
        cell: ({ row }) => (
          <div className="flex justify-end">
            <Button
              variant="outline"
              size="sm"
              onClick={() => onView(row.original)}
            >
              Details <ChevronRight />
            </Button>
          </div>
        ),
      },
    ],
    [onView],
  );

  const table = useReactTable({
    data: candidates,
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
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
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
          {table.getRowModel().rows.map((row) => (
            <TableRow key={row.id}>
              {row.getVisibleCells().map((cell) => (
                <TableCell key={cell.id} className="whitespace-nowrap">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Card>
  );
}

function SortableHeader({
  column,
  label,
}: {
  column: Column<DerivedCandidate, unknown>;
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
