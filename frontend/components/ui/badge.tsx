import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva("inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-semibold transition-colors", {
  variants: {
    variant: {
      default: "border-transparent bg-primary/10 text-primary",
      secondary: "border-transparent bg-secondary text-secondary-foreground",
      outline: "border-border bg-background text-muted-foreground",
      success: "border-emerald-500/20 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
      warning: "border-amber-500/20 bg-amber-500/10 text-amber-700 dark:text-amber-300",
      danger: "border-rose-500/20 bg-rose-500/10 text-rose-600 dark:text-rose-400",
    },
  },
  defaultVariants: { variant: "default" },
});

function Badge({ className, variant, ...props }: React.HTMLAttributes<HTMLDivElement> & VariantProps<typeof badgeVariants>) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}
export { Badge, badgeVariants };
