import { formatDateTime } from "@/lib/dateFormatter";
import type { ExitSuggestion as ExitSuggestionType } from "@/types";

interface ExitSuggestionProps {
  suggestion: ExitSuggestionType | null;
}

export default function ExitSuggestion({ suggestion }: ExitSuggestionProps) {
  return (
    <section className="card">
      <h3>Exit Suggestion</h3>
      {!suggestion ? (
        <p>No suggestion available.</p>
      ) : (
        <div className="grid-two">
          <p>Today target: {formatDateTime(suggestion.suggested_exit_today)}</p>
          <p>Month deficit target: {formatDateTime(suggestion.suggested_exit_month)}</p>
        </div>
      )}
    </section>
  );
}
