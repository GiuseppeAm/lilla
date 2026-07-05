import type {
  BudgetData,
  MasterCV,
  MasterCVOut,
  Preferences,
  PreferencesOut,
  ScheduleData,
  UsageSummary,
} from "./types";

class ApiError extends Error {}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* non-JSON body */
    }
    throw new ApiError(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  async getCV(): Promise<MasterCVOut | null> {
    const res = await fetch("/api/cv");
    if (res.status === 404) return null;
    return json<MasterCVOut>(res);
  },

  async uploadCV(file: File): Promise<MasterCVOut> {
    const body = new FormData();
    body.append("file", file);
    return json<MasterCVOut>(await fetch("/api/cv/upload", { method: "POST", body }));
  },

  async saveCV(cv: MasterCV): Promise<MasterCVOut> {
    return json<MasterCVOut>(
      await fetch("/api/cv", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cv),
      }),
    );
  },

  async getPreferences(): Promise<PreferencesOut> {
    return json<PreferencesOut>(await fetch("/api/preferences"));
  },

  async savePreferences(p: Preferences): Promise<PreferencesOut> {
    return json<PreferencesOut>(
      await fetch("/api/preferences", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(p),
      }),
    );
  },

  async getUsageSummary(): Promise<UsageSummary> {
    return json<UsageSummary>(await fetch("/api/usage/summary"));
  },

  async saveBudget(b: BudgetData): Promise<void> {
    await json(
      await fetch("/api/usage/budget", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(b),
      }),
    );
  },

  async getSchedule(): Promise<ScheduleData> {
    return json<ScheduleData>(await fetch("/api/schedule"));
  },

  async saveSchedule(s: ScheduleData): Promise<ScheduleData> {
    return json<ScheduleData>(
      await fetch("/api/schedule", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(s),
      }),
    );
  },
};
