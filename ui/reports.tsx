import { useEffect, useState } from "react";
import { Flag } from "lucide-react";
import { reasons, type ModerationTarget } from "./content-moderation";

export type ReportKind = "post" | "listing" | "game" | "social" | "study";
type Report = {
  id: number;
  kind: ReportKind;
  target: number;
  title?: string;
  body: string;
  name: string;
  photo: number;
  category: string;
  detail: string;
  created: number;
};
type Translate = (key: string) => string;
const labels = {
  game: "Play Together",
  post: "Lost & Found",
  listing: "Marketplace",
  social: "Social",
  study: "Study Help",
};

export function ReportForm({
  t,
  busy,
  submit,
}: {
  t: Translate;
  busy: boolean;
  submit: (data: FormData) => void;
}) {
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        submit(new FormData(e.currentTarget));
      }}
    >
      <label>
        {t("Category")}
        <select name="category">
          {reasons.map((reason) => (
            <option key={reason} value={reason}>
              {t(reason)}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t("Details (optional)")}
        <textarea name="detail" maxLength={300} rows={4} dir="auto" />
      </label>
      <button className="primary" disabled={busy}>
        <Flag />
        {t("Send report")}
      </button>
    </form>
  );
}

export function Reports({
  api,
  t,
  lang,
  moderate,
  focus,
}: {
  api: <T>(path: string, data?: Record<string, string>) => Promise<T>;
  t: Translate;
  lang: string;
  moderate: (target: ModerationTarget) => void;
  focus?: number;
}) {
  const [rows, setRows] = useState<Report[]>();
  const [error, setError] = useState("");
  const [revision, reload] = useState(0);
  useEffect(() => {
    let active = true;
    async function fetchQueue() {
      try {
        const result = await api<{ reports: Report[] }>("admin/reports");
        if (active) setRows(result.reports);
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Try again");
      }
    }
    fetchQueue();
    const timer = setInterval(fetchQueue, 6000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [revision, api]);
  async function dismiss(id: number) {
    try {
      await api("admin/reports/" + id + "/dismiss", {});
      setError("");
      reload((v) => v + 1);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Try again");
    }
  }
  return (
    <div className="report-queue">
      {error && (
        <p className="error" role="alert">
          {t(error)}
        </p>
      )}
      {rows?.length === 0 && (
        <p className="admin-empty">{t("No open reports")}</p>
      )}
      {!rows && !error && <p>{t("Loading")}</p>}
      {rows &&
        [...rows]
          .sort((a, b) => Number(b.id === focus) - Number(a.id === focus))
          .map((r) => {
            return (
              <div className="admin-panel flag-review" key={r.id}>
                <div>
                  <strong>
                    #{r.id} · {t(labels[r.kind])} · {t(r.category)}
                  </strong>
                  <small>
                    {new Date(r.created * 1000).toLocaleString(lang)}
                  </small>
                  <p dir="auto">{r.detail}</p>
                </div>
                <div className="report-subject">
                  {!!r.photo && (
                    <img
                      src={"/api/admin/reports/" + r.id + "/photo"}
                      alt={t("Photo")}
                    />
                  )}
                  <div>
                    <strong>
                      {r.title ? t(r.title) : t("No longer available")}
                    </strong>
                    <small>{r.name}</small>
                    <p dir="auto">{r.body}</p>
                  </div>
                </div>
                <div className="row">
                  <button className="outline" onClick={() => dismiss(r.id)}>
                    {t("Dismiss report")}
                  </button>
                  {r.title && (
                    <button
                      className="primary"
                      onClick={() =>
                        moderate({
                          kind: r.kind,
                          id: r.target,
                          label: r.title!,
                        })
                      }
                    >
                      {t("Moderate post")}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
    </div>
  );
}
