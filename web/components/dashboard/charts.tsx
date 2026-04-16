"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type {
  BreakdownItem,
  CampaignPerformance,
  CityCoverage,
  FunnelStage,
} from "@/lib/types";
import { Card, CardHeading, CardTitle } from "@/components/ui/card";

const chartPalette = ["#155e75", "#d97757", "#7b8f6a", "#f59e0b", "#475569"];

export function FunnelChart({ funnel }: { funnel: FunnelStage[] }) {
  return (
    <Card className="h-[420px]">
      <div className="mb-6">
        <CardTitle>Funnel conversion</CardTitle>
        <CardHeading>Reach to meeting progression</CardHeading>
      </div>
      <ResponsiveContainer width="100%" height="88%">
        <BarChart data={funnel} layout="vertical" margin={{ left: 10, right: 12 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
          <XAxis type="number" tick={{ fill: "#64748b", fontSize: 12 }} />
          <YAxis
            type="category"
            dataKey="stage"
            tick={{ fill: "#0f172a", fontSize: 12 }}
            width={85}
          />
          <Tooltip
            cursor={{ fill: "rgba(21, 94, 117, 0.08)" }}
            contentStyle={{
              borderRadius: 20,
              borderColor: "#e2e8f0",
              boxShadow: "0 20px 60px -24px rgba(15, 23, 42, 0.35)",
            }}
          />
          <Bar dataKey="count" radius={[0, 12, 12, 0]} fill="#155e75" />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}

export function CampaignPerformanceChart({
  campaigns,
}: {
  campaigns: CampaignPerformance[];
}) {
  return (
    <Card className="h-[420px]">
      <div className="mb-6">
        <CardTitle>Campaign-wise performance</CardTitle>
        <CardHeading>Reply and meeting quality</CardHeading>
      </div>
      <ResponsiveContainer width="100%" height="88%">
        <BarChart data={campaigns} margin={{ left: 0, right: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fill: "#64748b", fontSize: 12 }}
            interval={0}
            angle={-12}
            textAnchor="end"
            height={64}
          />
          <YAxis tick={{ fill: "#64748b", fontSize: 12 }} />
          <Tooltip
            contentStyle={{
              borderRadius: 20,
              borderColor: "#e2e8f0",
              boxShadow: "0 20px 60px -24px rgba(15, 23, 42, 0.35)",
            }}
          />
          <Bar dataKey="replyRate" name="Reply rate %" radius={[10, 10, 0, 0]} fill="#d97757" />
          <Bar dataKey="meetingRate" name="Meeting rate %" radius={[10, 10, 0, 0]} fill="#7b8f6a" />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}

export function CityCoverageChart({ cities }: { cities: CityCoverage[] }) {
  return (
    <Card className="h-[420px]">
      <div className="mb-6">
        <CardTitle>City-wise coverage</CardTitle>
        <CardHeading>Engagement depth by market</CardHeading>
      </div>
      <ResponsiveContainer width="100%" height="88%">
        <BarChart data={cities} margin={{ left: 0, right: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis dataKey="city" tick={{ fill: "#64748b", fontSize: 12 }} />
          <YAxis tick={{ fill: "#64748b", fontSize: 12 }} />
          <Tooltip
            contentStyle={{
              borderRadius: 20,
              borderColor: "#e2e8f0",
              boxShadow: "0 20px 60px -24px rgba(15, 23, 42, 0.35)",
            }}
          />
          <Bar
            dataKey="targetDistributors"
            name="Target distributors"
            fill="#cbd5e1"
            radius={[10, 10, 0, 0]}
          />
          <Bar
            dataKey="engagedDistributors"
            name="Engaged distributors"
            fill="#155e75"
            radius={[10, 10, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}

export function BreakdownDonut({
  title,
  heading,
  data,
}: {
  title: string;
  heading: string;
  data: BreakdownItem[];
}) {
  return (
    <Card className="h-[420px]">
      <div className="mb-6">
        <CardTitle>{title}</CardTitle>
        <CardHeading>{heading}</CardHeading>
      </div>
      <div className="grid h-[88%] gap-4 lg:grid-cols-[1.1fr_0.9fr]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              innerRadius={72}
              outerRadius={112}
              paddingAngle={3}
              dataKey="value"
            >
              {data.map((entry, index) => (
                <Cell key={entry.label} fill={chartPalette[index % chartPalette.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                borderRadius: 20,
                borderColor: "#e2e8f0",
                boxShadow: "0 20px 60px -24px rgba(15, 23, 42, 0.35)",
              }}
            />
          </PieChart>
        </ResponsiveContainer>
        <div className="space-y-3 self-center">
          {data.map((entry, index) => (
            <div
              key={entry.label}
              className="flex items-center justify-between rounded-2xl bg-slate-50 px-4 py-3"
            >
              <div className="flex items-center gap-3">
                <span
                  className="h-3 w-3 rounded-full"
                  style={{ backgroundColor: chartPalette[index % chartPalette.length] }}
                />
                <span className="text-sm font-medium text-slate-700">{entry.label}</span>
              </div>
              <span className="text-sm font-semibold text-slate-900">{entry.value}</span>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}

