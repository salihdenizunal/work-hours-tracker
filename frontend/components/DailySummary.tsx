import { formatDate, formatHoursMinutes } from "@/lib/dateFormatter";
import type { DailySummary as DailySummaryType } from "@/types";

interface DailySummaryProps {
  summary: DailySummaryType | null;
}

export default function DailySummary({ summary }: DailySummaryProps) {
  return (
    <section className="card">
      <h3>Daily Summary</h3>
      {!summary ? (
        <p>No data available.</p>
      ) : (
        <div className="grid-two">
          <p>Worked: {formatHoursMinutes(summary.worked_hours)}</p>
          <p>Expected: {formatHoursMinutes(summary.expected_hours)}</p>
          <p>Balance: {formatHoursMinutes(summary.balance_hours)}</p>
          <p>Date: {formatDate(summary.date)}</p>
        </div>
      )}
    </section>
  );
}
