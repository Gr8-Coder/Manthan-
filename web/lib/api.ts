import { demoSnapshot } from "@/lib/demo-data";
import type { DashboardSnapshot, UploadBatch } from "@/lib/types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function getDashboardSnapshot(): Promise<DashboardSnapshot> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/dashboard/overview`, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`Failed to load dashboard: ${response.status}`);
    }

    return (await response.json()) as DashboardSnapshot;
  } catch {
    return demoSnapshot;
  }
}

export async function getRecentUploads(): Promise<UploadBatch[]> {
  const response = await fetch(`${API_BASE_URL}/api/uploads?limit=8`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load uploads: ${response.status}`);
  }

  return (await response.json()) as UploadBatch[];
}
