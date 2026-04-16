import {
  BellRing,
  CalendarClock,
  CircleAlert,
  Radar,
  Sparkles,
} from "lucide-react";

import type { ActionItem, MeetingSummary, SignalInsight } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeading, CardTitle } from "@/components/ui/card";

function priorityTone(priority: ActionItem["priority"]) {
  if (priority === "High") {
    return "attention" as const;
  }

  if (priority === "Medium") {
    return "positive" as const;
  }

  return "neutral" as const;
}

export function NarrativeSignals({
  objections,
  distributorNeeds,
}: {
  objections: string[];
  distributorNeeds: string[];
}) {
  return (
    <Card className="space-y-8">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-2">
          <CardTitle>Qualitative intelligence</CardTitle>
          <CardHeading>What the conversations are really saying</CardHeading>
        </div>
        <div className="rounded-2xl bg-slate-900 p-3 text-white">
          <Sparkles className="h-5 w-5" />
        </div>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">
            <CircleAlert className="h-4 w-4" />
            Recurring objections
          </div>
          <div className="space-y-3">
            {objections.map((objection) => (
              <div
                key={objection}
                className="rounded-2xl border border-amber-200 bg-amber-50/70 px-4 py-4 text-sm leading-6 text-slate-700"
              >
                {objection}
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">
            <BellRing className="h-4 w-4" />
            Distributor needs
          </div>
          <div className="space-y-3">
            {distributorNeeds.map((need) => (
              <div
                key={need}
                className="rounded-2xl border border-teal-200 bg-teal-50/70 px-4 py-4 text-sm leading-6 text-slate-700"
              >
                {need}
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

export function ActionQueue({ items }: { items: ActionItem[] }) {
  return (
    <Card className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-2">
          <CardTitle>Next best actions</CardTitle>
          <CardHeading>Follow-up queue</CardHeading>
        </div>
        <div className="rounded-2xl bg-terracotta p-3 text-white">
          <CalendarClock className="h-5 w-5" />
        </div>
      </div>
      <div className="space-y-4">
        {items.map((item) => (
          <div
            key={`${item.title}-${item.deadline}`}
            className="rounded-[24px] border border-slate-200 bg-slate-50/80 p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h4 className="text-lg font-semibold text-slate-900">{item.title}</h4>
              <Badge tone={priorityTone(item.priority)}>{item.priority}</Badge>
            </div>
            <p className="mt-3 text-sm leading-6 text-slate-600">{item.reason}</p>
            <div className="mt-4 flex flex-wrap gap-4 text-sm text-slate-500">
              <span>Owner: {item.owner}</span>
              <span>Deadline: {item.deadline}</span>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function MeetingTimeline({ meetings }: { meetings: MeetingSummary[] }) {
  return (
    <Card className="space-y-6">
      <div className="space-y-2">
        <CardTitle>Meeting intelligence</CardTitle>
        <CardHeading>Recent call and meeting summaries</CardHeading>
      </div>
      <div className="space-y-4">
        {meetings.map((meeting) => (
          <div
            key={`${meeting.title}-${meeting.account}`}
            className="rounded-[24px] border border-slate-200 bg-white px-5 py-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h4 className="text-lg font-semibold text-slate-900">{meeting.title}</h4>
                <p className="text-sm text-slate-500">{meeting.account}</p>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={meeting.buyingSignal ? "positive" : "neutral"}>
                  {meeting.buyingSignal ? "Buying signal" : "Watchlist"}
                </Badge>
                <Badge tone={meeting.urgency === "High" ? "attention" : "neutral"}>
                  {meeting.urgency}
                </Badge>
              </div>
            </div>
            <p className="mt-4 text-sm leading-6 text-slate-600">{meeting.summary}</p>
            <div className="mt-4 rounded-2xl bg-slate-50 px-4 py-3 text-sm font-medium text-slate-700">
              Next step: {meeting.nextStep}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

function signalTone(sentiment: SignalInsight["sentiment"]) {
  if (sentiment === "Positive") {
    return "positive" as const;
  }

  if (sentiment === "Concerned" || sentiment === "Negative") {
    return "attention" as const;
  }

  return "neutral" as const;
}

export function SignalRadar({ signals = [] }: { signals?: SignalInsight[] }) {
  return (
    <Card className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-2">
          <CardTitle>Signal analysis</CardTitle>
          <CardHeading>Sentiment and cues from meeting and call notes</CardHeading>
        </div>
        <div className="rounded-2xl bg-slate-900 p-3 text-white">
          <Radar className="h-5 w-5" />
        </div>
      </div>
      <div className="space-y-4">
        {signals.length === 0 ? (
          <div className="rounded-[24px] border border-slate-200 bg-slate-50/80 p-5 text-sm leading-6 text-slate-600">
            Signal cards will appear here once meeting notes or calling summaries are available.
          </div>
        ) : null}
        {signals.map((signal) => (
          <div
            key={`${signal.account}-${signal.signalType}`}
            className="rounded-[24px] border border-slate-200 bg-slate-50/80 p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h4 className="text-lg font-semibold text-slate-900">{signal.title}</h4>
                <p className="text-sm text-slate-500">{signal.account}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={signalTone(signal.sentiment)}>{signal.sentiment}</Badge>
                <Badge tone="neutral">{signal.signalType}</Badge>
              </div>
            </div>
            <p className="mt-4 text-sm leading-6 text-slate-600">{signal.evidence}</p>
            <div className="mt-4 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-700">
              Recommendation: {signal.recommendation}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}
