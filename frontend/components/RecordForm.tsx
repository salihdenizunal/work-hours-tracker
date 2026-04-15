"use client";

import { useState } from "react";
import type { RecordType } from "@/types";

type FormMode = "record" | "personalLeave" | "hourlyMedicalLeave" | "medicalReport" | "annualLeave";
const POLICY_CHANGE_DATE = "2026-04-13";
const MAX_PERSONAL_LEAVE_MINUTES_PER_REQUEST = 4 * 60;

interface RecordFormProps {
  selectedDate: string;
  isDateValid: boolean;
  canAddRecord: boolean;
  canAddMedicalReport: boolean;
  canAddAnnualLeave: boolean;
  canAddPersonalLeave: boolean;
  canAddHourlyMedicalLeave: boolean;
  isMedicalReportDay: boolean;
  isAnnualLeaveDay: boolean;
  isPersonalLeaveDay: boolean;
  isHourlyMedicalLeaveDay: boolean;
  hasRecordsOnSelectedDay: boolean;
  isBlockedLeaveDay: boolean;
  isSunday: boolean;
  onSubmit: (isoDatetime: string, type: RecordType) => Promise<void>;
  onAddMedicalReport: () => Promise<void>;
  onAddAnnualLeave: () => Promise<void>;
  onAddPersonalLeave: (startTime: string, endTime: string) => Promise<void>;
  onAddHourlyMedicalLeave: (startTime: string, endTime: string) => Promise<void>;
}

function currentTimeValue(): string {
  const now = new Date();
  const hours = String(now.getHours()).padStart(2, "0");
  const minutes = String(now.getMinutes()).padStart(2, "0");
  return `${hours}:${minutes}`;
}

function formatSelectedDate(dateValue: string): string {
  const parts = dateValue.split("-");
  if (parts.length !== 3) {
    return dateValue;
  }

  const [year, month, day] = parts;
  return `${day}/${month}/${year}`;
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

export default function RecordForm({
  selectedDate,
  isDateValid,
  canAddRecord,
  canAddMedicalReport,
  canAddAnnualLeave,
  canAddPersonalLeave,
  canAddHourlyMedicalLeave,
  isMedicalReportDay,
  isAnnualLeaveDay,
  isPersonalLeaveDay,
  isHourlyMedicalLeaveDay,
  hasRecordsOnSelectedDay,
  isBlockedLeaveDay,
  isSunday,
  onSubmit,
  onAddMedicalReport,
  onAddAnnualLeave,
  onAddPersonalLeave,
  onAddHourlyMedicalLeave,
}: RecordFormProps) {
  const [mode, setMode] = useState<FormMode>("record");
  const [timeValue, setTimeValue] = useState(currentTimeValue());
  const [type, setType] = useState<RecordType>("entry");
  const [submitting, setSubmitting] = useState(false);
  const [leaveStart, setLeaveStart] = useState("09:00");
  const [leaveEnd, setLeaveEnd] = useState("11:00");
  const [medicalLeaveStart, setMedicalLeaveStart] = useState("09:00");
  const [medicalLeaveEnd, setMedicalLeaveEnd] = useState("11:00");
  const policyInEffect = selectedDate >= POLICY_CHANGE_DATE;
  const leaveStartMinutes = parseTimeToMinutes(leaveStart);
  const leaveEndMinutes = parseTimeToMinutes(leaveEnd);
  const leaveDurationMinutes =
    leaveStartMinutes !== null && leaveEndMinutes !== null ? leaveEndMinutes - leaveStartMinutes : null;
  const exceedsHalfDayLimit =
    policyInEffect && leaveDurationMinutes !== null && leaveDurationMinutes > MAX_PERSONAL_LEAVE_MINUTES_PER_REQUEST;

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!isDateValid) {
      return;
    }

    if (mode === "record" && (!timeValue || !canAddRecord)) return;
    if (mode === "personalLeave" && (!canAddPersonalLeave || !leaveStart || !leaveEnd || leaveEnd <= leaveStart || exceedsHalfDayLimit)) return;
    if (mode === "hourlyMedicalLeave" && (!canAddHourlyMedicalLeave || !medicalLeaveStart || !medicalLeaveEnd || medicalLeaveEnd <= medicalLeaveStart)) return;
    if (mode === "medicalReport" && !canAddMedicalReport) return;
    if (mode === "annualLeave" && !canAddAnnualLeave) return;

    setSubmitting(true);
    try {
      if (mode === "record") {
        const localDatetime = `${selectedDate}T${timeValue}:00`;
        await onSubmit(localDatetime, type);
      } else if (mode === "personalLeave") {
        await onAddPersonalLeave(leaveStart, leaveEnd);
      } else if (mode === "hourlyMedicalLeave") {
        await onAddHourlyMedicalLeave(medicalLeaveStart, medicalLeaveEnd);
      } else if (mode === "medicalReport") {
        await onAddMedicalReport();
      } else {
        await onAddAnnualLeave();
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <h3>Add Record</h3>
      <p>Selected date: {formatSelectedDate(selectedDate)}</p>
      {!isDateValid && <p className="error">Pick a valid date first to add records.</p>}
      {(isMedicalReportDay || isAnnualLeaveDay) && (
        <p>This day is marked as a medical report or annual leave and excluded from workload accumulation.</p>
      )}
      {!isBlockedLeaveDay && hasRecordsOnSelectedDay && (
        <p>This day already has records, so full-day leave cannot be added.</p>
      )}
      {isPersonalLeaveDay && !isBlockedLeaveDay && (
        <p>This day has personal leave intervals. Full-day leave cannot be added on top of hourly leave.</p>
      )}

      <div className="mode-toggle-group">
        <button
          type="button"
          className={mode === "record" ? "mode-toggle-button mode-toggle-button-active" : "mode-toggle-button"}
          onClick={() => setMode("record")}
        >
          Entry / Exit
        </button>
        <button
          type="button"
          className={mode === "personalLeave" ? "mode-toggle-button mode-toggle-button-active" : "mode-toggle-button"}
          onClick={() => setMode("personalLeave")}
        >
          Personal Leave
        </button>
        <button
          type="button"
          className={mode === "hourlyMedicalLeave" ? "mode-toggle-button mode-toggle-button-active" : "mode-toggle-button"}
          onClick={() => setMode("hourlyMedicalLeave")}
        >
          Hourly Medical Leave
        </button>
        <button
          type="button"
          className={mode === "medicalReport" ? "mode-toggle-button mode-toggle-button-active" : "mode-toggle-button"}
          onClick={() => setMode("medicalReport")}
        >
          Medical Report
        </button>
        <button
          type="button"
          className={mode === "annualLeave" ? "mode-toggle-button mode-toggle-button-active" : "mode-toggle-button"}
          onClick={() => setMode("annualLeave")}
        >
          Annual Leave
        </button>
      </div>

      {mode === "record" && isSunday && isDateValid && (
        <p className="error">Entry and exit records cannot be added on Sundays.</p>
      )}
      {mode === "record" && !isSunday && isDateValid && (isMedicalReportDay || isAnnualLeaveDay) && (
        <p className="error">Entry and exit records cannot be added on full-day leave dates.</p>
      )}
      {mode === "record" && (
        <>
          <label>
            Time
            <input
              type="time"
              value={timeValue}
              onChange={(e) => setTimeValue(e.target.value)}
              required
              disabled={!isDateValid || !canAddRecord}
            />
          </label>
          <label>
            Type
            <select value={type} onChange={(e) => setType(e.target.value as RecordType)} disabled={!isDateValid || !canAddRecord}>
              <option value="entry">Entry</option>
              <option value="exit">Exit</option>
            </select>
          </label>
        </>
      )}

      {mode === "personalLeave" && (
        <>
          {isSunday && isDateValid && (
            <p className="error">Personal leave cannot be added on Sundays.</p>
          )}
          {!isSunday && !canAddPersonalLeave && isDateValid && (
            <p className="error">Personal leave cannot be added on a full-day leave date.</p>
          )}
          <div className="grid-two">
            <label>
              Start Time
              <input
                type="time"
                value={leaveStart}
                onChange={(e) => setLeaveStart(e.target.value)}
                required
                disabled={!isDateValid || !canAddPersonalLeave}
              />
            </label>
            <label>
              End Time
              <input
                type="time"
                value={leaveEnd}
                onChange={(e) => setLeaveEnd(e.target.value)}
                required
                disabled={!isDateValid || !canAddPersonalLeave}
              />
            </label>
          </div>
          {leaveStart && leaveEnd && leaveEnd <= leaveStart && (
            <p className="error">End time must be later than start time.</p>
          )}
          {exceedsHalfDayLimit && (
            <p className="error">From 13.04.2026, personal leave is limited to a maximum of 4 hours per request.</p>
          )}
          {policyInEffect && (
            <p>Yearly personal leave allowance is 27 hours from 13.04.2026.</p>
          )}
        </>
      )}

      {mode === "hourlyMedicalLeave" && (
        <>
          {isSunday && isDateValid && (
            <p className="error">Hourly medical leave cannot be added on Sundays.</p>
          )}
          {!isSunday && !canAddHourlyMedicalLeave && isDateValid && (
            <p className="error">Hourly medical leave cannot be added on a day with annual leave or medical report.</p>
          )}
          <div className="grid-two">
            <label>
              Start Time
              <input
                type="time"
                value={medicalLeaveStart}
                onChange={(e) => setMedicalLeaveStart(e.target.value)}
                required
                disabled={!isDateValid || !canAddHourlyMedicalLeave}
              />
            </label>
            <label>
              End Time
              <input
                type="time"
                value={medicalLeaveEnd}
                onChange={(e) => setMedicalLeaveEnd(e.target.value)}
                required
                disabled={!isDateValid || !canAddHourlyMedicalLeave}
              />
            </label>
          </div>
          {medicalLeaveStart && medicalLeaveEnd && medicalLeaveEnd <= medicalLeaveStart && (
            <p className="error">End time must be later than start time.</p>
          )}
        </>
      )}

      {mode === "medicalReport" && (
        <>
          {isSunday && isDateValid && <p className="error">Medical report cannot be added on Sundays.</p>}
          {!isSunday && !canAddMedicalReport && isDateValid && (
            <p className="error">
              {isMedicalReportDay
                ? "Medical report is already added for this day."
                : hasRecordsOnSelectedDay
                  ? "Medical report cannot be added on a day with records."
                  : isAnnualLeaveDay
                    ? "Medical report cannot be added because annual leave exists for this day."
                    : isPersonalLeaveDay
                      ? "Medical report cannot be added because personal leave exists for this day."
                      : "Medical report cannot be added for this day."}
            </p>
          )}
        </>
      )}

      {mode === "annualLeave" && (
        <>
          {isSunday && isDateValid && <p className="error">Annual leave cannot be added on Sundays.</p>}
          {!isSunday && !canAddAnnualLeave && isDateValid && (
            <p className="error">
              {isAnnualLeaveDay
                ? "Annual leave is already added for this day."
                : hasRecordsOnSelectedDay
                  ? "Annual leave cannot be added on a day with records."
                  : isMedicalReportDay
                    ? "Annual leave cannot be added because medical report exists for this day."
                    : isPersonalLeaveDay
                      ? "Annual leave cannot be added because personal leave exists for this day."
                      : "Annual leave cannot be added for this day."}
            </p>
          )}
        </>
      )}

      <button
        type="submit"
        disabled={
          submitting
          || !isDateValid
          || (mode === "record"
            ? !canAddRecord || !timeValue
            : mode === "personalLeave"
              ? !canAddPersonalLeave || !leaveStart || !leaveEnd || leaveEnd <= leaveStart || exceedsHalfDayLimit
              : mode === "hourlyMedicalLeave"
                ? !canAddHourlyMedicalLeave || !medicalLeaveStart || !medicalLeaveEnd || medicalLeaveEnd <= medicalLeaveStart
                : mode === "medicalReport"
                  ? !canAddMedicalReport
                  : !canAddAnnualLeave)
        }
      >
        {submitting ? "Adding..." : "Add Record"}
      </button>
    </form>
  );
}
