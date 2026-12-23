/** A threshold crossing event: one repeating dip in one star's brightness. Times are in days. */
export interface Tce {
  kepid: string;
  period: number;
  t0: number;
  duration: number;
}

export interface Thresholds {
  low: number;
  high: number;
}

export type Classification = "FALSE POSITIVE" | "CANDIDATE" | "CONFIRMED";

const COLUMN_NAMES = {
  kepid: ["kepid", "kepler_id"],
  period: ["tce_period", "period"],
  t0: ["tce_time0bk", "t0"],
  duration: ["tce_duration", "duration"],
};

const withoutLeadingZeros = (kepid: string) => kepid.replace(/^0+(?=\d)/, "");

function splitCsvLine(line: string): string[] {
  const cells = [""];
  let quoted = false;
  for (const char of line) {
    if (char === '"') quoted = !quoted;
    else if (char === "," && !quoted) cells.push("");
    else cells[cells.length - 1] += char;
  }
  return cells.map((cell) => cell.trim());
}

/**
 * Read TCEs from a CSV file, such as a NASA Exoplanet Archive export.
 *
 * The archive's `tce_duration` column is in hours, so it is converted to days here.
 * A column named `duration` is taken to be in days already.
 */
export function parseTceCsv(text: string): { tces: Tce[]; skipped: number } {
  const lines = text
    .replace(/^\ufeff/, "")
    .split(/\r?\n/)
    .filter((line) => line.trim() && !line.startsWith("#"));
  if (lines.length === 0) throw new Error("The CSV file is empty.");

  const header = splitCsvLine(lines[0]).map((name) => name.toLowerCase());
  const column = (names: string[]) => header.findIndex((name) => names.includes(name));
  const missing = Object.values(COLUMN_NAMES).filter((names) => column(names) === -1);
  if (missing.length > 0) {
    throw new Error(`The CSV file is missing these columns: ${missing.map(([name]) => name).join(", ")}`);
  }
  const kepidColumn = column(COLUMN_NAMES.kepid);
  const periodColumn = column(COLUMN_NAMES.period);
  const t0Column = column(COLUMN_NAMES.t0);
  const durationColumn = column(COLUMN_NAMES.duration);
  const durationUnitsPerDay = header[durationColumn] === "tce_duration" ? 24 : 1;

  const tces: Tce[] = [];
  for (const line of lines.slice(1)) {
    const cells = splitCsvLine(line);
    const number = (index: number) => (cells[index] ? Number(cells[index]) : NaN);
    const tce = {
      kepid: withoutLeadingZeros(cells[kepidColumn] ?? ""),
      period: number(periodColumn),
      t0: number(t0Column),
      duration: number(durationColumn) / durationUnitsPerDay,
    };
    const usable =
      /^\d+$/.test(tce.kepid) &&
      Number.isFinite(tce.period) &&
      Number.isFinite(tce.t0) &&
      tce.duration > 0 &&
      tce.duration < tce.period;
    if (usable) tces.push(tce);
  }
  return { tces, skipped: lines.length - 1 - tces.length };
}

/** Group Kepler light curves by star. Only long-cadence files are used: the model was trained on them. */
export function groupFitsByStar(files: File[]): Map<string, File[]> {
  const stars = new Map<string, File[]>();
  for (const file of files) {
    const match = /^kplr(\d+)-\d+_llc\.fits$/i.exec(file.name);
    if (!match) continue;
    const kepid = withoutLeadingZeros(match[1]);
    stars.set(kepid, [...(stars.get(kepid) ?? []), file]);
  }
  return stars;
}

export function classify(score: number, { low, high }: Thresholds): Classification {
  if (score < low) return "FALSE POSITIVE";
  return score > high ? "CONFIRMED" : "CANDIDATE";
}
