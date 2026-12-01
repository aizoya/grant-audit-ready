// Recorded Muse Ember runs, read from the same file the web app uses.
// The phone app never calls the model directly: live checks run on the
// server (api/check.py), where the API key and the cost cap live.

export const SITE = "https://grantaudit.aizoya.com";

export type Evidence = { doc: string; page: number; quote: string };
export type Finding = { code: string; severity: string; message: string; evidence: Evidence[] };
export type Report = {
  findings: Finding[];
  passed_checks: string[];
  dropped_unverified: number;
  cost_usd: number;
  disclaimer?: string;
};
export type Run = {
  id: string;
  title: string;
  blurb: string;
  model: string;
  run_cost_usd: number;
  recorded_at: string;
  synthetic: boolean;
  report: Report;
};

export async function loadRuns(): Promise<Run[]> {
  const res = await fetch(`${SITE}/demo-runs.json`);
  if (!res.ok) throw new Error(`Could not load sample runs (HTTP ${res.status})`);
  return (await res.json()) as Run[];
}

const DOCS: Record<string, string> = {
  sefa: "Awards schedule",
  statements: "Financial statements",
  prior: "Prior-year findings",
};
export const docName = (d: string) => DOCS[d] ?? d;

export function checkLabel(code: string): string {
  if (code.startsWith("aln_")) return `Award number ${code.slice(4)}`;
  const prior = code.match(/^prior_finding_(.+)_referenced$/);
  if (prior) return `Prior finding ${prior[1]} answered`;
  const fixed: Record<string, string> = {
    sefa_total: "Awards schedule adds up",
    sefa_vs_financial_statements: "Awards match the statements",
    threshold_applicability: "Single Audit threshold",
    auditor_report_date: "Auditor's report date",
    period_match: "Periods match",
  };
  return fixed[code] ?? code.replace(/_/g, " ");
}

export const money = (usd: number) =>
  usd < 0.01 ? `$${usd.toFixed(6).replace(/0+$/, "")}` : `$${usd.toFixed(2)}`;
