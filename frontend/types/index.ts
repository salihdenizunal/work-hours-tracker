export type RecordType = "entry" | "exit";

export interface RecordItem {
  id: number;
  datetime: string;
  type: RecordType;
}

export interface DailySummary {
  date: string;
  worked_hours: number;
  expected_hours: number;
  balance_hours: number;
}

export interface MonthlySummary {
  month: string;
  working_days: number;
  total_worked_hours: number;
  expected_hours: number;
  balance_hours: number;
  personal_leave_remaining_hours: number;
}

export interface ExitSuggestion {
  date: string;
  suggested_exit_today: string | null;
  suggested_exit_month: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface MedicalReport {
  id: number;
  day: string;
  created_at: string;
}

export interface AnnualLeave {
  id: number;
  day: string;
  created_at: string;
}

export interface PersonalLeave {
  id: number;
  day: string;
  start_time: string;
  end_time: string;
  created_at: string;
}

export interface HourlyMedicalLeave {
  id: number;
  day: string;
  start_time: string;
  end_time: string;
  created_at: string;
}

export interface DashboardData {
  records: RecordItem[];
  daily_summary: DailySummary;
  monthly_summary: MonthlySummary;
  suggestion: ExitSuggestion;
  medical_reports: MedicalReport[];
  annual_leaves: AnnualLeave[];
  personal_leaves: PersonalLeave[];
  hourly_medical_leaves: HourlyMedicalLeave[];
}
