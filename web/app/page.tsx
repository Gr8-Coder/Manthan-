import { ArrowRight, BrainCircuit, DatabaseZap, MapPinned } from "lucide-react";

import {
  BreakdownDonut,
  CampaignPerformanceChart,
  CityCoverageChart,
  FunnelChart,
} from "@/components/dashboard/charts";
import { ImportWorkbench } from "@/components/dashboard/import-workbench";
import { MetricGrid } from "@/components/dashboard/metric-grid";
import {
  ActionQueue,
  MeetingTimeline,
  NarrativeSignals,
  SignalRadar,
} from "@/components/dashboard/qualitative-panel";
import { Badge } from "@/components/ui/badge";
import { getDashboardSnapshot } from "@/lib/api";

export default async function HomePage() {
  const snapshot = await getDashboardSnapshot();

  return (
    <main className="dashboard-shell min-h-screen">
      <div className="mx-auto flex w-full max-w-7xl flex-col gap-8 px-4 py-6 sm:px-6 lg:px-8 lg:py-10">
        <section className="overflow-hidden rounded-[36px] border border-slate-200/70 bg-slate-950 px-6 py-8 text-white shadow-float sm:px-8 lg:px-10 lg:py-10">
          <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
            <div className="space-y-6">
              <Badge tone="positive">{snapshot.sourceMode}</Badge>
              <div className="max-w-3xl space-y-4">
                <h1 className="text-4xl font-semibold leading-tight sm:text-5xl">
                  Manthan&apos;s operating cockpit for outreach, meeting intelligence,
                  and distributor coverage.
                </h1>
                <p className="max-w-2xl text-base leading-7 text-slate-300 sm:text-lg">
                  One dashboard for campaign output, city-wise penetration, reply
                  intent, objections, meeting takeaways, and the next actions your
                  team should take.
                </p>
              </div>
              <div className="flex flex-wrap gap-3 text-sm text-slate-300">
                <div className="rounded-full border border-white/10 px-4 py-2">
                  Last updated: {new Date(snapshot.lastUpdated).toLocaleString()}
                </div>
                <div className="rounded-full border border-white/10 px-4 py-2">
                  Quantitative + qualitative signal blend
                </div>
              </div>
            </div>
            <div className="grid gap-4 rounded-[28px] bg-white/5 p-5 backdrop-blur">
              <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1">
                <div className="rounded-[24px] border border-white/10 bg-white/5 p-5">
                  <DatabaseZap className="mb-3 h-5 w-5 text-amber-300" />
                  <p className="text-sm uppercase tracking-[0.2em] text-slate-400">
                    Unified data
                  </p>
                  <p className="mt-2 text-sm leading-6 text-slate-200">
                    Email exports, spreadsheets, and meeting notes mapped into one
                    dashboard schema.
                  </p>
                </div>
                <div className="rounded-[24px] border border-white/10 bg-white/5 p-5">
                  <BrainCircuit className="mb-3 h-5 w-5 text-emerald-300" />
                  <p className="text-sm uppercase tracking-[0.2em] text-slate-400">
                    AI-ready layer
                  </p>
                  <p className="mt-2 text-sm leading-6 text-slate-200">
                    Built to support tagging, summarization, follow-up scoring, and
                    agentic workflows later.
                  </p>
                </div>
                <div className="rounded-[24px] border border-white/10 bg-white/5 p-5">
                  <MapPinned className="mb-3 h-5 w-5 text-sky-300" />
                  <p className="text-sm uppercase tracking-[0.2em] text-slate-400">
                    Territory clarity
                  </p>
                  <p className="mt-2 text-sm leading-6 text-slate-200">
                    City-wise distributor engagement and funnel movement in one
                    view.
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2 rounded-[24px] bg-white px-5 py-4 text-sm font-medium text-slate-900">
                Import files and switch into live operating mode
                <ArrowRight className="h-4 w-4" />
              </div>
            </div>
          </div>
        </section>

        <ImportWorkbench />

        <MetricGrid metrics={snapshot.metrics} />

        <section className="grid gap-6 xl:grid-cols-2">
          <FunnelChart funnel={snapshot.funnel} />
          <CampaignPerformanceChart campaigns={snapshot.campaigns} />
        </section>

        <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
          <CityCoverageChart cities={snapshot.cityCoverage} />
          <BreakdownDonut
            title="Reply intent"
            heading="Intent mix from conversations"
            data={snapshot.intents}
          />
        </section>

        <section className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
          <BreakdownDonut
            title="Sentiment"
            heading="How the market is reacting"
            data={snapshot.sentiments}
          />
          <SignalRadar signals={snapshot.signalInsights} />
        </section>

        <NarrativeSignals
          objections={snapshot.objections}
          distributorNeeds={snapshot.distributorNeeds}
        />

        <section className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
          <ActionQueue items={snapshot.actionQueue} />
          <MeetingTimeline meetings={snapshot.meetings} />
        </section>
      </div>
    </main>
  );
}
