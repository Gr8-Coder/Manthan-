import * as React from "react";

import { cn } from "@/lib/utils";

export const Card = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, ...props }, ref) => (
  <div
    ref={ref}
    className={cn(
      "rounded-[28px] border border-slate-200/70 bg-white/90 p-6 shadow-float backdrop-blur",
      className,
    )}
    {...props}
  />
));

Card.displayName = "Card";

export const CardTitle = React.forwardRef<
  HTMLParagraphElement,
  React.HTMLAttributes<HTMLParagraphElement>
>(({ className, ...props }, ref) => (
  <p
    ref={ref}
    className={cn(
      "text-sm font-semibold uppercase tracking-[0.2em] text-slate-500",
      className,
    )}
    {...props}
  />
));

CardTitle.displayName = "CardTitle";

export const CardHeading = React.forwardRef<
  HTMLHeadingElement,
  React.HTMLAttributes<HTMLHeadingElement>
>(({ className, ...props }, ref) => (
  <h3
    ref={ref}
    className={cn("text-2xl font-semibold text-slate-900", className)}
    {...props}
  />
));

CardHeading.displayName = "CardHeading";

