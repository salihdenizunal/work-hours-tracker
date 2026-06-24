/**
 * Format date string (YYYY-MM-DD) to DD/MM/YYYY
 */
export function formatDate(dateString: string): string {
  if (!dateString) return "N/A";
  const [year, month, day] = dateString.split("-");
  return `${day}/${month}/${year}`;
}

/**
 * Format datetime string (ISO format) to "DD/MM/YYYY, HH:MM:SS"
 * Parses naive local datetimes without applying UTC offset shifts.
 */
export function formatDateTime(datetimeString: string | null): string {
  if (!datetimeString) return "N/A";

  const match = datetimeString.match(
    /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?/
  );
  if (match) {
    const [, year, month, day, hours = "00", minutes = "00", seconds = "00"] = match;
    return `${day}/${month}/${year}, ${hours}:${minutes}:${seconds}`;
  }

  const date = new Date(datetimeString);
  if (Number.isNaN(date.getTime())) {
    return "N/A";
  }

  const day = String(date.getDate()).padStart(2, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const year = date.getFullYear();
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  const seconds = String(date.getSeconds()).padStart(2, "0");

  return `${day}/${month}/${year}, ${hours}:${minutes}:${seconds}`;
}

/**
 * Format month string (YYYY-MM) to "MMMM YYYY"
 */
export function formatMonth(monthString: string): string {
  if (!monthString) return "N/A";
  const [year, month] = monthString.split("-");
  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];
  return `${monthNames[parseInt(month) - 1]} ${year}`;
}

/**
 * Format time string (HH:MM:SS) to time range display
 */
export function formatTimeRange(startTime: string, endTime: string): string {
  return `${startTime.slice(0, 5)}-${endTime.slice(0, 5)}`;
}

/**
 * Format decimal hours to "Xh Ym" (e.g. 2.56 -> "2h 34m")
 */
export function formatHoursMinutes(hoursValue: number): string {
  const totalMinutes = Math.round(hoursValue * 60);
  const sign = totalMinutes < 0 ? "-" : "";
  const absoluteMinutes = Math.abs(totalMinutes);
  const hours = Math.floor(absoluteMinutes / 60);
  const minutes = absoluteMinutes % 60;

  return `${sign}${hours}h ${minutes}m`;
}
