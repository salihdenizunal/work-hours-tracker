import { clearToken, getToken } from "@/lib/auth";
import type {
  AnnualLeave,
  DailySummary,
  DashboardData,
  ExitSuggestion,
  HourlyMedicalLeave,
  MedicalReport,
  MonthlySummary,
  PersonalLeave,
  RecordItem,
  RecordType,
  TokenResponse,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit, auth = true): Promise<T> {
  const headers = new Headers(init?.headers || {});
  headers.set("Content-Type", "application/json");

  if (auth) {
    const token = getToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    if (res.status === 401 && auth) {
      clearToken();
      throw new Error("Session expired. Please log in again.");
    }

    let message = "";
    const contentType = res.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      const body = (await res.json()) as { detail?: unknown };
      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body.detail)) {
        message = body.detail
          .map((item) => {
            if (typeof item === "string") return item;
            if (item && typeof item === "object" && "msg" in item) {
              const maybeMsg = (item as { msg?: unknown }).msg;
              return typeof maybeMsg === "string" ? maybeMsg : JSON.stringify(item);
            }
            return JSON.stringify(item);
          })
          .join(", ");
      } else if (body.detail !== undefined) {
        message = JSON.stringify(body.detail);
      }
    } else {
      message = await res.text();
    }

    throw new Error(message || `Request failed: ${res.status}`);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const contentType = res.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) {
    return undefined as T;
  }

  return (await res.json()) as T;
}

export async function signup(username: string, password: string): Promise<TokenResponse> {
  return request<TokenResponse>("/auth/signup", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  }, false);
}

export async function login(username: string, password: string): Promise<TokenResponse> {
  return request<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  }, false);
}

export async function addRecord(datetime: string, type: RecordType): Promise<RecordItem> {
  return request<RecordItem>("/records", {
    method: "POST",
    body: JSON.stringify({ datetime, type }),
  });
}

export async function updateRecord(recordId: number, datetime: string, type: RecordType): Promise<RecordItem> {
  return request<RecordItem>(`/records/${recordId}`, {
    method: "PUT",
    body: JSON.stringify({ datetime, type }),
  });
}

export async function deleteRecord(recordId: number): Promise<void> {
  await request<unknown>(`/records/${recordId}`, {
    method: "DELETE",
  });
}

export async function getRecords(date: string): Promise<RecordItem[]> {
  return request<RecordItem[]>(`/records?date=${date}`);
}

export async function getMonthlyRecords(month: string): Promise<RecordItem[]> {
  return request<RecordItem[]>(`/records/month?month=${month}`);
}

export async function getDailySummary(date: string, clockTime?: string): Promise<DailySummary> {
  const clockTimeQuery = clockTime ? `&clock_time=${clockTime}` : "";
  return request<DailySummary>(`/summary/daily?date=${date}${clockTimeQuery}`);
}

export async function getMonthlySummary(month: string, throughDate?: string, clockTime?: string): Promise<MonthlySummary> {
  const throughDateQuery = throughDate ? `&through_date=${throughDate}` : "";
  const clockTimeQuery = clockTime ? `&clock_time=${clockTime}` : "";
  return request<MonthlySummary>(`/summary/monthly?month=${month}${throughDateQuery}${clockTimeQuery}`);
}

export async function getExitSuggestion(date: string, clockTime?: string): Promise<ExitSuggestion> {
  const clockTimeQuery = clockTime ? `&clock_time=${clockTime}` : "";
  return request<ExitSuggestion>(`/suggest-exit?date=${date}${clockTimeQuery}`);
}

export async function getDashboard(date: string, clockTime?: string, signal?: AbortSignal): Promise<DashboardData> {
  const clockTimeQuery = clockTime ? `&clock_time=${clockTime}` : "";
  return request<DashboardData>(`/dashboard?date=${date}${clockTimeQuery}`, { signal });
}

export async function createMedicalReport(day: string): Promise<MedicalReport> {
  return request<MedicalReport>("/medical-reports", {
    method: "POST",
    body: JSON.stringify({ day }),
  });
}

export async function deleteMedicalReport(day: string): Promise<void> {
  await request<unknown>(`/medical-reports?day=${day}`, {
    method: "DELETE",
  });
}

export async function getMedicalReports(month: string): Promise<MedicalReport[]> {
  return request<MedicalReport[]>(`/medical-reports?month=${month}`);
}

export async function createAnnualLeave(day: string): Promise<AnnualLeave> {
  return request<AnnualLeave>("/annual-leaves", {
    method: "POST",
    body: JSON.stringify({ day }),
  });
}

export async function deleteAnnualLeave(day: string): Promise<void> {
  await request<unknown>(`/annual-leaves?day=${day}`, {
    method: "DELETE",
  });
}

export async function getAnnualLeaves(month: string): Promise<AnnualLeave[]> {
  return request<AnnualLeave[]>(`/annual-leaves?month=${month}`);
}

export async function createPersonalLeave(day: string, startTime: string, endTime: string): Promise<PersonalLeave> {
  return request<PersonalLeave>("/personal-leaves", {
    method: "POST",
    body: JSON.stringify({ day, start_time: startTime, end_time: endTime }),
  });
}

export async function deletePersonalLeave(leaveId: number): Promise<void> {
  await request<unknown>(`/personal-leaves/${leaveId}`, {
    method: "DELETE",
  });
}

export async function updatePersonalLeave(leaveId: number, startTime: string, endTime: string): Promise<PersonalLeave> {
  return request<PersonalLeave>(`/personal-leaves/${leaveId}`, {
    method: "PUT",
    body: JSON.stringify({ start_time: startTime, end_time: endTime }),
  });
}

export async function getPersonalLeaves(month: string): Promise<PersonalLeave[]> {
  return request<PersonalLeave[]>(`/personal-leaves?month=${month}`);
}

export async function createHourlyMedicalLeave(day: string, startTime: string, endTime: string): Promise<HourlyMedicalLeave> {
  return request<HourlyMedicalLeave>("/hourly-medical-leaves", {
    method: "POST",
    body: JSON.stringify({ day, start_time: startTime, end_time: endTime }),
  });
}

export async function deleteHourlyMedicalLeave(leaveId: number): Promise<void> {
  await request<unknown>(`/hourly-medical-leaves/${leaveId}`, {
    method: "DELETE",
  });
}

export async function updateHourlyMedicalLeave(leaveId: number, startTime: string, endTime: string): Promise<HourlyMedicalLeave> {
  return request<HourlyMedicalLeave>(`/hourly-medical-leaves/${leaveId}`, {
    method: "PUT",
    body: JSON.stringify({ start_time: startTime, end_time: endTime }),
  });
}

export async function getHourlyMedicalLeaves(month: string): Promise<HourlyMedicalLeave[]> {
  return request<HourlyMedicalLeave[]>(`/hourly-medical-leaves?month=${month}`);
}
