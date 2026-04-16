import { ArrowUpRight, Clock3, MailOpen, MessageSquareQuote } from "lucide-react";

import type { MetricCardData } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeading, CardTitle } from "@/components/ui/card";

const icons = [MailOpen, ArrowUpRight, MessageSquareQuote, Clock3];

export function MetricGrid({ metrics }: { metrics: MetricCardData[] }) {
  return (
    <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
      {metrics.map((metric, index) => {
        const Icon = icons[index % icons.length];

        return (
          <Card
            key={metric.label}
            className="relative overflow-hidden bg-gradient-to-br from-white via-white to-slate-50"
          >
            <div className="absolute right-0 top-0 h-24 w-24 rounded-full bg-gradient-to-br from-amber-200/25 to-teal-300/15 blur-2xl" />
            <div className="relative space-y-4">
              <div className="flex items-center justify-between">
                <div className="rounded-2xl bg-slate-900 p-3 text-white">
                  <Icon className="h-5 w-5" />
                </div>
                <Badge tone={metric.tone}>{metric.delta}</Badge>
              </div>
              <div className="space-y-2">
                <CardTitle>{metric.label}</CardTitle>
                <CardHeading className="text-4xl">{metric.value}</CardHeading>
                <p className="text-sm leading-6 text-slate-600">{metric.helper}</p>
              </div>
            </div>
          </Card>
        );
      })}
    </section>
  );
}

