"use client";
import * as ProgressPrimitive from "@radix-ui/react-progress";
import * as React from "react";
import { cn } from "@/lib/utils";

function Progress({ className, value = 0, ...props }: React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root>) {
  const safeValue = Math.min(100, Math.max(0, value ?? 0));
  return <ProgressPrimitive.Root className={cn("relative h-2 w-full overflow-hidden rounded-full bg-secondary", className)} value={safeValue} {...props}>
    <ProgressPrimitive.Indicator className="h-full w-full flex-1 bg-primary transition-transform duration-500 ease-out" style={{ transform: `translateX(-${100 - safeValue}%)` }} />
  </ProgressPrimitive.Root>;
}
export { Progress };
