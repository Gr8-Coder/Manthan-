"use client";

import { useEffect, useState, useTransition, type ChangeEvent } from "react";
import { useRouter } from "next/navigation";
import {
  CheckCircle2,
  CircleAlert,
  FileSpreadsheet,
  Loader2,
  RefreshCcw,
  UploadCloud,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardHeading, CardTitle } from "@/components/ui/card";
import { API_BASE_URL, getRecentUploads } from "@/lib/api";
import type { UploadBatch } from "@/lib/types";

const sourceCards = [
  {
    title: "Reporting workbook",
    description:
      "Parses the multi-sheet daily workbook for distributor outreach, Jr Professionals activity, and calling remarks.",
  },
  {
    title: "Zoho exports",
    description:
      "Supports open summaries and click exports, including pricing-page intent detection.",
  },
  {
    title: "GMass exports",
    description:
      "Supports GMass open reports and folds them into live engagement totals automatically.",
  },
];

function statusTone(status: string) {
  if (status === "completed") {
    return "positive" as const;
  }

  if (status === "failed") {
    return "attention" as const;
  }

  return "neutral" as const;
}

export function ImportWorkbench() {
  const router = useRouter();
  const [uploads, setUploads] = useState<UploadBatch[]>([]);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isRefreshing, startTransition] = useTransition();

  async function loadUploads() {
    try {
      const recent = await getRecentUploads();
      setUploads(recent);
    } catch {
      setUploads([]);
    }
  }

  useEffect(() => {
    void loadUploads();
  }, []);

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    if (!files.length) {
      return;
    }

    setIsBusy(true);
    setError(null);

    try {
      for (const file of files) {
        const payload = new FormData();
        payload.append("file", file);
        payload.append("source", "dashboard_upload");

        const response = await fetch(`${API_BASE_URL}/api/uploads`, {
          method: "POST",
          body: payload,
        });

        if (!response.ok) {
          const body = await response.text();
          throw new Error(body || `Upload failed for ${file.name}`);
        }
      }

      await loadUploads();
      startTransition(() => {
        router.refresh();
      });
    } catch (uploadError) {
      setError(
        uploadError instanceof Error
          ? uploadError.message
          : "The upload could not be completed.",
      );
    } finally {
      setIsBusy(false);
      event.target.value = "";
    }
  }

  return (
    <section className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
      <Card className="space-y-6 overflow-hidden bg-gradient-to-br from-white via-white to-slate-50">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-2">
            <CardTitle>Import workbench</CardTitle>
            <CardHeading>Load the day&apos;s real files into the dashboard</CardHeading>
          </div>
          <div className="rounded-2xl bg-slate-900 p-3 text-white">
            <UploadCloud className="h-5 w-5" />
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          {sourceCards.map((card) => (
            <div
              key={card.title}
              className="rounded-[24px] border border-slate-200 bg-slate-50/80 p-4"
            >
              <div className="mb-3 rounded-2xl bg-white p-3 text-slate-900 shadow-sm">
                <FileSpreadsheet className="h-5 w-5" />
              </div>
              <h4 className="text-base font-semibold text-slate-900">{card.title}</h4>
              <p className="mt-2 text-sm leading-6 text-slate-600">{card.description}</p>
            </div>
          ))}
        </div>

        <div className="rounded-[28px] border border-dashed border-slate-300 bg-slate-50/80 p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-2">
              <p className="text-lg font-semibold text-slate-900">
                Upload CSV, XLSX, TXT, or MD files
              </p>
              <p className="text-sm leading-6 text-slate-600">
                Multi-file upload is supported. After import, the page refreshes into
                live metrics derived from the uploaded data.
              </p>
            </div>
            <label className="inline-flex cursor-pointer items-center justify-center rounded-full bg-slate-950 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800">
              {isBusy ? "Uploading..." : "Choose files"}
              <input
                type="file"
                multiple
                className="hidden"
                onChange={handleUpload}
                disabled={isBusy}
              />
            </label>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3 text-sm">
            <button
              type="button"
              onClick={() => {
                void loadUploads();
                startTransition(() => {
                  router.refresh();
                });
              }}
              className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-4 py-2 font-medium text-slate-700"
            >
              {isRefreshing ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <RefreshCcw className="h-4 w-4" />
              )}
              Refresh dashboard
            </button>
            {isBusy ? (
              <span className="inline-flex items-center gap-2 text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin" />
                Importing files in the background
              </span>
            ) : null}
          </div>

          {error ? (
            <div className="mt-4 flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
              <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          ) : null}
        </div>
      </Card>

      <Card className="space-y-6">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-2">
            <CardTitle>Recent imports</CardTitle>
            <CardHeading>Type detection and row counts</CardHeading>
          </div>
          <div className="rounded-2xl bg-emerald-50 p-3 text-emerald-700">
            <CheckCircle2 className="h-5 w-5" />
          </div>
        </div>

        <div className="space-y-4">
          {uploads.length === 0 ? (
            <div className="rounded-[24px] border border-slate-200 bg-slate-50/80 p-5 text-sm leading-6 text-slate-600">
              No files have been uploaded yet. Start with the reporting workbook,
              Zoho opens/clicks, and GMass open reports.
            </div>
          ) : null}

          {uploads.map((upload) => (
            <div
              key={upload.id}
              className="rounded-[24px] border border-slate-200 bg-slate-50/80 p-5"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h4 className="text-base font-semibold text-slate-900">
                    {upload.filename}
                  </h4>
                  <p className="mt-1 text-sm text-slate-500">
                    {upload.document_type ?? "Detecting type"} · {upload.rows_ingested} rows
                  </p>
                </div>
                <Badge tone={statusTone(upload.status)}>{upload.status}</Badge>
              </div>
              {upload.notes ? (
                <p className="mt-3 text-sm leading-6 text-slate-600">{upload.notes}</p>
              ) : null}
            </div>
          ))}
        </div>
      </Card>
    </section>
  );
}
