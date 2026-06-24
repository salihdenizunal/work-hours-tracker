"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import DailySummary from "@/components/DailySummary";
import ExitSuggestion from "@/components/ExitSuggestion";
import MonthlySummary from "@/components/MonthlySummary";
import RecordForm from "@/components/RecordForm";
import { AuthProvider } from "@/components/AuthProvider";
import {
  createAnnualLeave,
  addRecord,
  createMedicalReport,
  createPersonalLeave,
  createHourlyMedicalLeave,
  deleteRecord,
  deleteAnnualLeave,
  deleteMedicalReport,
  deletePersonalLeave,
  deleteHourlyMedicalLeave,
  getDashboard,
  updatePersonalLeave,
  updateHourlyMedicalLeave,
  updateRecord,
} from "@/lib/api";
import { clearToken, getToken } from "@/lib/auth";
import { formatDate, formatDateTime, formatTimeRange } from "@/lib/dateFormatter";
import type {
  DailySummary as DailySummaryType,
  ExitSuggestion as ExitSuggestionType,
  AnnualLeave,
  HourlyMedicalLeave,
  MedicalReport,
  MonthlySummary as MonthlySummaryType,
  PersonalLeave,
  RecordItem,
  RecordType,
} from "@/types";

const POLICY_CHANGE_DATE = "2026-04-13";
const MAX_PERSONAL_LEAVE_MINUTES_PER_REQUEST = 4 * 60;

function toDateKey(d: Date): string {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function localClockTimeKey(d: Date): string {
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  const ss = String(d.getSeconds()).padStart(2, "0");
  return `${hh}:${mm}:${ss}`;
}

function isValidDateKey(value: string): boolean {
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!match) {
    return false;
  }

  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);

  const parsed = new Date(Date.UTC(year, month - 1, day));
  if (Number.isNaN(parsed.getTime())) {
    return false;
  }

  return (
    parsed.getUTCFullYear() === year
    && parsed.getUTCMonth() === month - 1
    && parsed.getUTCDate() === day
  );
}

function isSundayDateKey(value: string): boolean {
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!match) {
    return false;
  }

  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const parsed = new Date(Date.UTC(year, month - 1, day));

  if (Number.isNaN(parsed.getTime())) {
    return false;
  }

  return parsed.getUTCDay() === 0;
}

function parseTimeToMinutes(value: string): number | null {
  const match = value.match(/^(\d{2}):(\d{2})$/);
  if (!match) {
    return null;
  }

  const hours = Number(match[1]);
  const minutes = Number(match[2]);
  if (Number.isNaN(hours) || Number.isNaN(minutes) || hours < 0 || hours > 23 || minutes < 0 || minutes > 59) {
    return null;
  }

  return (hours * 60) + minutes;
}

export default function DashboardPage() {
  const router = useRouter();
  const today = useMemo(() => new Date(), []);
  const loadRequestIdRef = useRef(0);
  const abortControllerRef = useRef<AbortController | null>(null);
  const [date, setDate] = useState<string>(toDateKey(today));
  const [records, setRecords] = useState<RecordItem[]>([]);
  const [dailySummary, setDailySummary] = useState<DailySummaryType | null>(null);
  const [monthlySummary, setMonthlySummary] = useState<MonthlySummaryType | null>(null);
  const [suggestion, setSuggestion] = useState<ExitSuggestionType | null>(null);
  const [medicalReports, setMedicalReports] = useState<MedicalReport[]>([]);
  const [annualLeaves, setAnnualLeaves] = useState<AnnualLeave[]>([]);
  const [personalLeaves, setPersonalLeaves] = useState<PersonalLeave[]>([]);
  const [hourlyMedicalLeaves, setHourlyMedicalLeaves] = useState<HourlyMedicalLeave[]>([]);
  const [error, setError] = useState("");
  const [editingRecordId, setEditingRecordId] = useState<number | null>(null);
  const [editTime, setEditTime] = useState("");
  const [editType, setEditType] = useState<RecordType>("entry");
  const [editingPersonalLeaveId, setEditingPersonalLeaveId] = useState<number | null>(null);
  const [editPersonalLeaveStart, setEditPersonalLeaveStart] = useState("09:00");
  const [editPersonalLeaveEnd, setEditPersonalLeaveEnd] = useState("11:00");

  const isDateValid = isValidDateKey(date);
  const isSunday = isDateValid && isSundayDateKey(date);
  const monthKey = date.slice(0, 7);
  const isMedicalReportDay = medicalReports.some((report) => report.day === date);
  const isAnnualLeaveDay = annualLeaves.some((leave) => leave.day === date);
  const isPersonalLeaveDay = personalLeaves.some((leave) => leave.day === date);
  const isHourlyMedicalLeaveDay = hourlyMedicalLeaves.some((leave) => leave.day === date);
  const isBlockedLeaveDay = isMedicalReportDay || isAnnualLeaveDay;
  const hasRecordsOnSelectedDay = records.length > 0;
  const canAddRecord = isDateValid && !isBlockedLeaveDay && !isSunday;
  const canAddMedicalReport = isDateValid && !isSunday && !hasRecordsOnSelectedDay && !isAnnualLeaveDay && !isMedicalReportDay && !isPersonalLeaveDay && !isHourlyMedicalLeaveDay;
  const canAddAnnualLeave = isDateValid && !isSunday && !hasRecordsOnSelectedDay && !isMedicalReportDay && !isAnnualLeaveDay && !isPersonalLeaveDay && !isHourlyMedicalLeaveDay;
  const canAddPersonalLeave = isDateValid && !isSunday && !isBlockedLeaveDay && !isHourlyMedicalLeaveDay;
  const canAddHourlyMedicalLeave = isDateValid && !isSunday && !isBlockedLeaveDay;
  const selectedDayMedicalReports = medicalReports.filter((report) => report.day === date);
  const selectedDayAnnualLeaves = annualLeaves.filter((leave) => leave.day === date);
  const selectedDayPersonalLeaves = personalLeaves.filter((leave) => leave.day === date);
  const selectedDayHourlyMedicalLeaves = hourlyMedicalLeaves.filter((leave) => leave.day === date);

  function ensureValidDate(): boolean {
    if (!isValidDateKey(date)) {
      setError("Please enter a valid date in YYYY-MM-DD format.");
      return false;
    }
    return true;
  }

  function clearDashboardData(): void {
    setRecords([]);
    setDailySummary(null);
    setMonthlySummary(null);
    setSuggestion(null);
    setMedicalReports([]);
    setAnnualLeaves([]);
    setPersonalLeaves([]);
    setHourlyMedicalLeaves([]);
  }

  const loadData = useCallback(async (selectedDate: string) => {
    if (!isValidDateKey(selectedDate)) {
      setError("Please enter a valid date in YYYY-MM-DD format.");
      return;
    }

    abortControllerRef.current?.abort();
    const abortController = new AbortController();
    abortControllerRef.current = abortController;

    const requestId = ++loadRequestIdRef.current;
    setError("");
    clearDashboardData();
    try {
      const clockTime = localClockTimeKey(new Date());
      const dashboard = await getDashboard(selectedDate, clockTime, abortController.signal);

      if (loadRequestIdRef.current !== requestId || abortController.signal.aborted) {
        return;
      }

      setRecords(dashboard.records);
      setDailySummary(dashboard.daily_summary);
      setMonthlySummary(dashboard.monthly_summary);
      setSuggestion(dashboard.suggestion);
      setMedicalReports(dashboard.medical_reports);
      setAnnualLeaves(dashboard.annual_leaves);
      setPersonalLeaves(dashboard.personal_leaves);
      setHourlyMedicalLeaves(dashboard.hourly_medical_leaves);
    } catch (err) {
      if (abortController.signal.aborted || loadRequestIdRef.current !== requestId || !getToken()) {
        return;
      }
      const message = err instanceof Error ? err.message : "Failed to load dashboard data";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }, [router]);

  useEffect(() => {
    if (!isDateValid) {
      setRecords([]);
      setDailySummary(null);
      setMonthlySummary(null);
      setSuggestion(null);
      setMedicalReports([]);
      setAnnualLeaves([]);
      setPersonalLeaves([]);
      setHourlyMedicalLeaves([]);
      cancelEditRecord();
      cancelEditPersonalLeave();
    }
  }, [isDateValid]);

  useEffect(() => {
    cancelEditRecord();
    cancelEditPersonalLeave();
    void loadData(date);
  }, [date, loadData]);

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

  async function handleAddRecord(datetime: string, type: RecordType): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    try {
      const createdRecord = await addRecord(datetime, type);
      setRecords((current) => {
        const filtered = current.filter((record) => record.id !== createdRecord.id);
        const next = [...filtered, createdRecord];
        return next.sort((left, right) => new Date(left.datetime).getTime() - new Date(right.datetime).getTime());
      });
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to save record";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleAddMedicalReport(): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await createMedicalReport(date);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to add medical report";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleRemoveMedicalReport(): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await deleteMedicalReport(date);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to remove medical report";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleDeleteMedicalReport(day: string): Promise<void> {
    await deleteMedicalReport(day);
    void loadData(date);
  }

  function handleLogout(): void {
    abortControllerRef.current?.abort();
    loadRequestIdRef.current += 1;
    setError("");
    clearToken();
    router.push("/login");
  }

  async function handleAddAnnualLeave(): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await createAnnualLeave(date);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to add annual leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleRemoveAnnualLeave(): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await deleteAnnualLeave(date);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to remove annual leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleDeleteAnnualLeave(day: string): Promise<void> {
    await deleteAnnualLeave(day);
    void loadData(date);
  }

  async function handleAddPersonalLeave(startTime: string, endTime: string): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await createPersonalLeave(date, startTime, endTime);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to add personal leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleAddHourlyMedicalLeave(startTime: string, endTime: string): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await createHourlyMedicalLeave(date, startTime, endTime);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to add hourly medical leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleDeletePersonalLeave(leaveId: number): Promise<void> {
    setError("");
    try {
      await deletePersonalLeave(leaveId);
      cancelEditPersonalLeave();
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to delete personal leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleDeleteHourlyMedicalLeave(leaveId: number): Promise<void> {
    setError("");
    try {
      await deleteHourlyMedicalLeave(leaveId);
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to delete hourly medical leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  function startEditRecord(record: RecordItem): void {
    const match = record.datetime.match(/T(\d{2}):(\d{2})/);
    const hh = match?.[1] ?? "00";
    const mm = match?.[2] ?? "00";
    setEditingRecordId(record.id);
    setEditTime(`${hh}:${mm}`);
    setEditType(record.type);
  }

  function cancelEditRecord(): void {
    setEditingRecordId(null);
    setEditTime("");
    setEditType("entry");
  }

  function startEditPersonalLeave(leave: PersonalLeave): void {
    setEditingPersonalLeaveId(leave.id);
    setEditPersonalLeaveStart(leave.start_time.slice(0, 5));
    setEditPersonalLeaveEnd(leave.end_time.slice(0, 5));
  }

  function cancelEditPersonalLeave(): void {
    setEditingPersonalLeaveId(null);
    setEditPersonalLeaveStart("09:00");
    setEditPersonalLeaveEnd("11:00");
  }

  async function handleUpdatePersonalLeave(leaveId: number): Promise<void> {
    if (!editPersonalLeaveStart || !editPersonalLeaveEnd || editPersonalLeaveEnd <= editPersonalLeaveStart) {
      setError("Please set a valid personal leave interval.");
      return;
    }

    const leave = personalLeaves.find((item) => item.id === leaveId);
    if (leave && leave.day >= POLICY_CHANGE_DATE) {
      const startMinutes = parseTimeToMinutes(editPersonalLeaveStart);
      const endMinutes = parseTimeToMinutes(editPersonalLeaveEnd);
      if (startMinutes === null || endMinutes === null || (endMinutes - startMinutes) > MAX_PERSONAL_LEAVE_MINUTES_PER_REQUEST) {
        setError("From 13.04.2026, personal leave is limited to a maximum of 4 hours per request.");
        return;
      }
    }

    setError("");
    try {
      await updatePersonalLeave(leaveId, editPersonalLeaveStart, editPersonalLeaveEnd);
      cancelEditPersonalLeave();
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to update personal leave";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleUpdateRecord(recordId: number): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }
    if (!editTime) {
      setError("Please select a valid time to update the record.");
      return;
    }

    setError("");
    try {
      const localDatetime = `${date}T${editTime}:00`;
      await updateRecord(recordId, localDatetime, editType);
      cancelEditRecord();
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to update record";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  async function handleDeleteRecord(recordId: number): Promise<void> {
    if (!ensureValidDate()) {
      return;
    }

    setError("");
    try {
      await deleteRecord(recordId);
      if (editingRecordId === recordId) {
        cancelEditRecord();
      }
      void loadData(date);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to delete record";
      if (message.includes("Session expired")) {
        router.replace("/login");
        return;
      }
      setError(message);
    }
  }

  return (
    <AuthProvider requireAuth={true}>
      <main className="page-grid">
      <section className="card">
        <label>
          Date
          <input
            type="date"
            value={date}
            onChange={(e) => {
              setDate(e.target.value);
              if (error) {
                setError("");
              }
            }}
          />
        </label>
        <button onClick={handleLogout}>Logout</button>
        {error && <p className="error">{error}</p>}
      </section>

      <RecordForm
        selectedDate={date}
        isDateValid={isDateValid}
        canAddRecord={canAddRecord}
        canAddMedicalReport={canAddMedicalReport}
        canAddAnnualLeave={canAddAnnualLeave}
        canAddPersonalLeave={canAddPersonalLeave}
        canAddHourlyMedicalLeave={canAddHourlyMedicalLeave}
        isMedicalReportDay={isMedicalReportDay}
        isAnnualLeaveDay={isAnnualLeaveDay}
        isPersonalLeaveDay={isPersonalLeaveDay}
        isHourlyMedicalLeaveDay={isHourlyMedicalLeaveDay}
        hasRecordsOnSelectedDay={hasRecordsOnSelectedDay}
        isBlockedLeaveDay={isBlockedLeaveDay}
        isSunday={isSunday}
        onSubmit={handleAddRecord}
        onAddMedicalReport={handleAddMedicalReport}
        onAddAnnualLeave={handleAddAnnualLeave}
        onAddPersonalLeave={handleAddPersonalLeave}
        onAddHourlyMedicalLeave={handleAddHourlyMedicalLeave}
      />

      <section className="card">
        <h3>Today Records</h3>
        <ul className="records-list">
          {records.map((item) => (
            <li key={item.id}>
              {editingRecordId === item.id ? (
                <div className="record-edit-grid">
                  <label>
                    Time
                    <input type="time" value={editTime} onChange={(e) => setEditTime(e.target.value)} />
                  </label>
                  <label>
                    Type
                    <select value={editType} onChange={(e) => setEditType(e.target.value as RecordType)}>
                      <option value="entry">Entry</option>
                      <option value="exit">Exit</option>
                    </select>
                  </label>
                  <div className="record-actions">
                    <button onClick={() => void handleUpdateRecord(item.id)} disabled={!isDateValid}>Save</button>
                    <button onClick={cancelEditRecord}>Cancel</button>
                  </div>
                </div>
              ) : (
                <div className="record-item-row">
                  <p>
                    <strong>{item.type.toUpperCase()}</strong> - {formatDateTime(item.datetime)}
                  </p>
                  <div className="record-actions">
                    <button
                      className="icon-action-button"
                      onClick={() => startEditRecord(item)}
                      aria-label="Edit record"
                      title="Edit record"
                    >
                      <span aria-hidden="true">✎</span>
                    </button>
                    <button
                      className="icon-action-button icon-action-button-danger"
                      onClick={() => void handleDeleteRecord(item.id)}
                      aria-label="Delete record"
                      title="Delete record"
                    >
                      <span aria-hidden="true">✕</span>
                    </button>
                  </div>
                </div>
              )}
            </li>
          ))}
          {selectedDayMedicalReports.map((report) => (
            <li key={`medical-${report.id}`}>
              <div className="record-item-row">
                <p>
                  <strong>MEDICAL REPORT</strong> - {formatDate(report.day)}
                </p>
                <div className="record-actions">
                  <button
                    className="icon-action-button icon-action-button-danger"
                    onClick={() => void handleDeleteMedicalReport(report.day)}
                    aria-label="Delete medical report"
                    title="Delete medical report"
                  >
                    <span aria-hidden="true">✕</span>
                  </button>
                </div>
              </div>
            </li>
          ))}
          {selectedDayAnnualLeaves.map((leave) => (
            <li key={`annual-${leave.id}`}>
              <div className="record-item-row">
                <p>
                  <strong>ANNUAL LEAVE</strong> - {formatDate(leave.day)}
                </p>
                <div className="record-actions">
                  <button
                    className="icon-action-button icon-action-button-danger"
                    onClick={() => void handleDeleteAnnualLeave(leave.day)}
                    aria-label="Delete annual leave"
                    title="Delete annual leave"
                  >
                    <span aria-hidden="true">✕</span>
                  </button>
                </div>
              </div>
            </li>
          ))}
          {selectedDayPersonalLeaves.map((leave) => (
            <li key={`personal-${leave.id}`}>
              {editingPersonalLeaveId === leave.id ? (
                <div className="record-edit-grid">
                  <div className="grid-two">
                    <label>
                      Start Time
                      <input
                        type="time"
                        value={editPersonalLeaveStart}
                        onChange={(e) => setEditPersonalLeaveStart(e.target.value)}
                      />
                    </label>
                    <label>
                      End Time
                      <input
                        type="time"
                        value={editPersonalLeaveEnd}
                        onChange={(e) => setEditPersonalLeaveEnd(e.target.value)}
                      />
                    </label>
                  </div>
                  <div className="record-actions">
                    <button
                      onClick={() => void handleUpdatePersonalLeave(leave.id)}
                      disabled={!editPersonalLeaveStart || !editPersonalLeaveEnd || editPersonalLeaveEnd <= editPersonalLeaveStart}
                    >
                      Save
                    </button>
                    <button onClick={cancelEditPersonalLeave}>Cancel</button>
                  </div>
                </div>
              ) : (
                <div className="record-item-row">
                  <p>
                    <strong>PERSONAL LEAVE</strong> - {formatDate(leave.day)} {formatTimeRange(leave.start_time, leave.end_time)}
                  </p>
                  <div className="record-actions">
                    <button
                      className="icon-action-button"
                      onClick={() => startEditPersonalLeave(leave)}
                      aria-label="Edit personal leave"
                      title="Edit personal leave"
                    >
                      <span aria-hidden="true">✎</span>
                    </button>
                    <button
                      className="icon-action-button icon-action-button-danger"
                      onClick={() => void handleDeletePersonalLeave(leave.id)}
                      aria-label="Delete personal leave"
                      title="Delete personal leave"
                    >
                      <span aria-hidden="true">✕</span>
                    </button>
                  </div>
                </div>
              )}
            </li>
          ))}
          {selectedDayHourlyMedicalLeaves.map((leave) => (
            <li key={`hourly-medical-${leave.id}`}>
              <div className="record-item-row">
                <p>
                  <strong>HOURLY MEDICAL LEAVE</strong> - {formatDate(leave.day)} {formatTimeRange(leave.start_time, leave.end_time)}
                </p>
                <div className="record-actions">
                  <button
                    className="icon-action-button icon-action-button-danger"
                    onClick={() => void handleDeleteHourlyMedicalLeave(leave.id)}
                    aria-label="Delete hourly medical leave"
                    title="Delete hourly medical leave"
                  >
                    <span aria-hidden="true">✕</span>
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <DailySummary summary={dailySummary} />
      <MonthlySummary summary={monthlySummary} />
      <ExitSuggestion suggestion={suggestion} />
    </main>
    </AuthProvider>
  );
}
