import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export function Attachment({ className, ...props }: HTMLAttributes<HTMLDivElement> & { size?: "default" | "sm" | "xs" }) {
  const size = props.size ?? "default";
  const { size: _, ...rest } = props;
  return <div data-size={size} className={cn("flex items-center gap-3 rounded-xl border bg-background p-4 data-[size=sm]:gap-2.5 data-[size=sm]:p-3 data-[size=xs]:gap-2 data-[size=xs]:p-2", className)} {...rest} />;
}

export function AttachmentMedia({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("flex size-10 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground [&_svg]:size-5", className)} {...props} />;
}

export function AttachmentContent({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("min-w-0 flex-1", className)} {...props} />;
}

export function AttachmentTitle({ className, ...props }: HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn("truncate text-sm font-medium", className)} {...props} />;
}

export function AttachmentDescription({ className, ...props }: HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn("mt-0.5 truncate text-xs text-muted-foreground", className)} {...props} />;
}
