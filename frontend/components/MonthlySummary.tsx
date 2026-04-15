import { formatHoursMinutes, formatMonth } from "@/lib/dateFormatter";
import type { MonthlySummary as MonthlySummaryType } from "@/types";

interface MonthlySummaryProps {
  summary: MonthlySummaryType | null;
}

export default function MonthlySummary({ summary }: MonthlySummaryProps) {
  return (
    <section className="card">
      <h3>Monthly Summary</h3>
      {!summary ? (
        <p>No month loaded yet.</p>
      ) : (
        <div className="grid-two">
          <p>Month: {formatMonth(summary.month)}</p>
          <p>Working days: {summary.working_days}</p>
          <p>Total worked: {formatHoursMinutes(summary.total_worked_hours)}</p>
          <p>Expected: {formatHoursMinutes(summary.expected_hours)}</p>
          <p>Balance: {formatHoursMinutes(summary.balance_hours)}</p>
          <p>Remaining personal leave: {formatHoursMinutes(summary.personal_leave_remaining_hours)}</p>
        </div>
      )}
    </section>
  );
}
