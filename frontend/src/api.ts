import type {
  ApplicationOut,
  BudgetData,
  MasterCV,
  MasterCVOut,
  NotifyResultOut,
  OpportunityOut,
  Preferences,
  PreferencesOut,
  ScanResultOut,
  ScheduleData,
  ScoringResultOut,
  SearchProfileData,
  SearchProfileOut,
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

  async getOpportunities(): Promise<OpportunityOut[]> {
    return json<OpportunityOut[]>(await fetch("/api/opportunities"));
  },

  async runScan(): Promise<ScanResultOut> {
    return json<ScanResultOut>(await fetch("/api/scan/run", { method: "POST" }));
  },

  async runScoring(): Promise<ScoringResultOut> {
    return json<ScoringResultOut>(await fetch("/api/score/run", { method: "POST" }));
  },

  async runNotify(): Promise<NotifyResultOut> {
    return json<NotifyResultOut>(await fetch("/api/notify/run", { method: "POST" }));
  },

  async getSearchProfile(): Promise<SearchProfileOut | null> {
    return json<SearchProfileOut | null>(await fetch("/api/search-profile"));
  },

  async saveSearchProfile(p: SearchProfileData): Promise<SearchProfileOut> {
    return json<SearchProfileOut>(
      await fetch("/api/search-profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(p),
      }),
    );
  },

  async rebuildSearchProfile(): Promise<SearchProfileOut> {
    return json<SearchProfileOut>(
      await fetch("/api/search-profile/rebuild", { method: "POST" }),
    );
  },

  async getApplication(opportunityId: number): Promise<ApplicationOut | null> {
    return json<ApplicationOut | null>(
      await fetch(`/api/opportunities/${opportunityId}/application`),
    );
  },

  async createApplication(opportunityId: number): Promise<ApplicationOut> {
    return json<ApplicationOut>(
      await fetch(`/api/opportunities/${opportunityId}/application`, { method: "POST" }),
    );
  },

  async regenerateSummary(opportunityId: number): Promise<ApplicationOut> {
    return json<ApplicationOut>(
      await fetch(`/api/opportunities/${opportunityId}/application/regenerate/summary`, {
        method: "POST",
      }),
    );
  },

  async regenerateExperience(opportunityId: number, index: number): Promise<ApplicationOut> {
    return json<ApplicationOut>(
      await fetch(`/api/opportunities/${opportunityId}/application/regenerate/experience`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ index }),
      }),
    );
  },

  async regenerateSkills(opportunityId: number): Promise<ApplicationOut> {
    return json<ApplicationOut>(
      await fetch(`/api/opportunities/${opportunityId}/application/regenerate/skills`, {
        method: "POST",
      }),
    );
  },

  async regenerateCoverLetter(opportunityId: number): Promise<ApplicationOut> {
    return json<ApplicationOut>(
      await fetch(`/api/opportunities/${opportunityId}/application/regenerate/cover-letter`, {
        method: "POST",
      }),
    );
  },
};
