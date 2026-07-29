import { AlertCircle, CheckCircle2, Loader2, RotateCcw, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { FileMeta } from "@/components/file-dropzone";
import type { UploadItem } from "@/lib/upload-types";

export function UploadStatus({ item, onRetry, onRemove }: { item: UploadItem; onRetry: () => void; onRemove: () => void }) {
  const busy = item.status === "uploading" || item.status === "processing";
  const status = item.status === "success" ? "Added to your library" : item.status === "error" ? item.error || "Upload failed" : item.status === "processing" ? "Extracting and indexing" : item.status === "uploading" ? "Uploading securely" : "Ready to process";
  return <Card className="upload-row"><div className="flex min-w-0 flex-1 items-center gap-3"><FileMeta file={item.file} /><div className="ml-auto hidden items-center gap-2 sm:flex">{item.status === "success" ? <CheckCircle2 className="h-4 w-4 text-emerald-500" /> : item.status === "error" ? <AlertCircle className="h-4 w-4 text-rose-500" /> : busy ? <Loader2 className="h-4 w-4 animate-spin text-primary" /> : null}<span className={`text-xs ${item.status === "error" ? "text-rose-500" : item.status === "success" ? "text-emerald-600 dark:text-emerald-400" : "text-muted-foreground"}`}>{status}</span></div></div><div className="mt-3 sm:mt-0 sm:w-48"><div className="mb-1.5 flex justify-between text-[11px] text-muted-foreground"><span className="sm:hidden">{status}</span><span>{item.progress}%</span></div><Progress value={item.progress} aria-label={`${item.file.name} upload progress`} /></div><div className="flex gap-1"><Button variant="ghost" size="icon" onClick={onRetry} disabled={busy} aria-label={`Retry ${item.file.name}`}><RotateCcw className="h-4 w-4" /></Button><Button variant="ghost" size="icon" onClick={onRemove} disabled={busy} aria-label={`Remove ${item.file.name}`}><Trash2 className="h-4 w-4" /></Button></div></Card>;
}
