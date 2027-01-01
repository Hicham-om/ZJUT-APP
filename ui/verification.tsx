import { useState } from "react";
import { BadgeCheck, Image } from "lucide-react";

export type VerificationTicket = {
  id: number;
  student: string;
  name: string;
  updated: number;
};

export function StudentBadge({ label }: { label: string }) {
  return (
    <span className="student-badge" role="img" aria-label={label} title={label}>
      <BadgeCheck aria-hidden="true" />
    </span>
  );
}

export function VerificationQueue({
  tickets,
  busy,
  t,
  decide,
}: {
  tickets: VerificationTicket[];
  busy: boolean;
  t: (label: string) => string;
  decide: (id: number, decision: "approve" | "reject") => void;
}) {
  const [selected, setSelected] = useState<number | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  if (!tickets.length)
    return <p className="admin-empty">{t("No pending verifications")}</p>;
  return (
    <div className="admin-panel">
      {tickets.map((ticket) => (
        <section className="ticket stack" key={ticket.id}>
          <b>
            <bdi>{ticket.name}</bdi> · <bdi>{ticket.student}</bdi>
          </b>
          <button
            className="outline"
            type="button"
            disabled={busy}
            onClick={() => {
              setFailed(false);
              setLoaded(false);
              setSelected(selected === ticket.id ? null : ticket.id);
            }}
          >
            <Image />
            {t(selected === ticket.id ? "Hide photo" : "View student card")}
          </button>
          {selected === ticket.id && (
            <>
              {failed ? (
                <p className="error" role="alert">
                  {t("Photo unavailable")}
                </p>
              ) : (
                <img
                  className="verification-photo"
                  src={"/api/admin/verifications/" + ticket.id + "/photo"}
                  alt={t("Submitted student card")}
                  onLoad={() => setLoaded(true)}
                  onError={() => setFailed(true)}
                />
              )}
              <p>
                {t("Check that the name and student ID match the account.")}
              </p>
              <div className="row verification-actions">
                <button
                  className="primary"
                  disabled={busy || !loaded}
                  onClick={() => decide(ticket.id, "approve")}
                >
                  {t("Approve verification")}
                </button>
                <button
                  className="outline"
                  disabled={busy || (!loaded && !failed)}
                  onClick={() => decide(ticket.id, "reject")}
                >
                  {t("Reject verification")}
                </button>
              </div>
            </>
          )}
        </section>
      ))}
    </div>
  );
}
