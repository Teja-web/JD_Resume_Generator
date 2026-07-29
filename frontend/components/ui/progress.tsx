"use client";

import * as ProgressPrimitive from "@radix-ui/react-progress";
import * as React from "react";

type ProgressProps = React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root>;

export function Progress({ className = "", value, ...props }: ProgressProps) {
  const safeValue = Math.min(100, Math.max(0, value ?? 0));

  return (
    <ProgressPrimitive.Root
      className={`ui-progress ${className}`}
      value={safeValue}
      {...props}
    >
      <ProgressPrimitive.Indicator
        className="ui-progress-indicator"
        style={{ transform: `translateX(-${100 - safeValue}%)` }}
      />
    </ProgressPrimitive.Root>
  );
}
