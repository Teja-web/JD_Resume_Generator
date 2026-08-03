import { ArrowRight, Sparkles } from "lucide-react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { ReactNode } from "react";

export function PageHeader({
  eyebrow,
  title,
  description,
  action,
  actionHref,
  actionElement,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: string;
  actionHref?: string;
  actionElement?: ReactNode;
}) {
  return (
    <div className="page-header">
      <div>
        <Badge
          variant="outline"
          className="mb-4 gap-1.5 uppercase tracking-[0.18em]"
        >
          <Sparkles className="h-3 w-3 text-primary" />
          {eyebrow}
        </Badge>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actionElement ??
        (action && actionHref ? (
          <Button asChild variant="outline" className="shrink-0">
            <Link href={actionHref}>
              {action}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
        ) : null)}
    </div>
  );
}
