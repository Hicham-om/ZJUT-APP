import { useEffect, useState } from "react";
import { ArrowLeft, Star } from "lucide-react";
import { StudentBadge } from "./verification";

export type ReviewKind = "game" | "listing";

type Review = { rating: number; comment: string };
type ReviewSummary = {
  average: number | null;
  count: number;
  name: string;
  self: boolean;
  eligible: boolean;
  own: Review | null;
  entries: (Review & {
    name: string;
    updated: number;
    demo: number;
    verified: number;
  })[];
};

type ReviewProps = {
  kind: ReviewKind;
  id: number;
  lang: string;
  t: (label: string) => string;
  api: <T>(path: string, data?: FormData) => Promise<T>;
  back: () => void;
};

const starValues = [1, 2, 3, 4, 5];

export function StudentReviews({ kind, id, lang, t, api, back }: ReviewProps) {
  const path = "reviews/" + kind + "/" + id;
  const [summary, setSummary] = useState<ReviewSummary | null>(null);
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");
  const number = (value: number) => value.toLocaleString(lang);
  const ratingLabel = (value: number) =>
    t("{rating} out of 5").replace("{rating}", number(value));

  useEffect(() => {
    let active = true;
    api<ReviewSummary>(path)
      .then((result) => {
        if (!active) return;
        setSummary(result);
        setRating(result.own?.rating ?? 0);
        setComment(result.own?.comment ?? "");
      })
      .catch((failure) => {
        if (active) setError(failure.message);
      });
    return () => {
      active = false;
    };
  }, [api, path]);

  return (
    <div className="stack reviews">
      <button type="button" className="plain review-back" onClick={back}>
        <ArrowLeft />
        {t("Back")}
      </button>
      {error && (
        <p className="error" role="alert">
          {t(error)}
        </p>
      )}
      {!summary ? (
        !error && <p role="status">{t("Loading")}</p>
      ) : (
        <>
          <div className="review-summary">
            <div>
              <h3>
                <bdi>{summary.name}</bdi>
              </h3>
              <small>
                {t("Reviews")} · {number(summary.count)}
              </small>
            </div>
            {summary.average !== null && (
              <b className="review-score">
                <Star aria-hidden="true" />
                <span aria-label={ratingLabel(summary.average)}>
                  {summary.average.toLocaleString(lang, {
                    minimumFractionDigits: 1,
                    maximumFractionDigits: 1,
                  })}
                  <small aria-hidden="true"> / 5</small>
                </span>
              </b>
            )}
          </div>
          {summary.eligible ? (
            <form
              className="stack review-form"
              onSubmit={async (event) => {
                event.preventDefault();
                if (busy || !rating) return;
                setError("");
                setSaved(false);
                setBusy(true);
                try {
                  setSummary(
                    await api<ReviewSummary>(
                      path,
                      new FormData(event.currentTarget),
                    ),
                  );
                  setSaved(true);
                } catch (failure) {
                  setError(
                    failure instanceof Error ? failure.message : "Try again",
                  );
                } finally {
                  setBusy(false);
                }
              }}
            >
              <fieldset className="review-field" disabled={busy}>
                <legend>
                  {t(summary.own ? "Your review" : "Leave a review")}
                </legend>
                <div className="review-stars" dir="ltr">
                  {starValues.map((value) => (
                    <label key={value}>
                      <input
                        type="radio"
                        name="rating"
                        value={value}
                        required
                        aria-label={ratingLabel(value)}
                        checked={rating === value}
                        onChange={() => {
                          setRating(value);
                          setSaved(false);
                        }}
                      />
                      <Star
                        className={value <= rating ? "filled" : ""}
                        aria-hidden="true"
                      />
                    </label>
                  ))}
                </div>
              </fieldset>
              <label>
                {t("Comment (optional)")}
                <textarea
                  name="comment"
                  dir="auto"
                  maxLength={500}
                  rows={3}
                  disabled={busy}
                  value={comment}
                  onChange={(event) => {
                    setComment(event.target.value);
                    setSaved(false);
                  }}
                />
              </label>
              <small>
                {t(
                  "Other signed-in students can see your display name and review.",
                )}
              </small>
              <button className="primary" disabled={busy || !rating}>
                {t("Save review")}
              </button>
              {saved && <p role="status">{t("Review saved")}</p>}
            </form>
          ) : (
            !summary.self && (
              <small>
                {t(
                  kind === "game"
                    ? "Players who joined can review the host after the game ends."
                    : "Review the seller after you’ve exchanged messages and the listing is sold.",
                )}
              </small>
            )
          )}
          {summary.entries.length ? (
            <div className="stack">
              <h3>{t("Recent reviews")}</h3>
              {summary.entries.map((entry, index) => (
                <div key={index} className="review-entry">
                  <div className="review-byline">
                    <strong>
                      <bdi>{entry.name}</bdi>
                      {!!entry.verified && (
                        <StudentBadge label={t("Verified student")} />
                      )}
                    </strong>
                    {entry.demo !== 0 && (
                      <small className="review-demo">{t("Demo review")}</small>
                    )}
                    <small>
                      {new Date(entry.updated * 1000).toLocaleDateString(lang, {
                        dateStyle: "medium",
                      })}
                    </small>
                  </div>
                  <div
                    className="review-stars review-stars-small"
                    dir="ltr"
                    role="img"
                    aria-label={ratingLabel(entry.rating)}
                  >
                    {starValues.map((value) => (
                      <Star
                        key={value}
                        className={value <= entry.rating ? "filled" : ""}
                        aria-hidden="true"
                      />
                    ))}
                  </div>
                  {entry.comment && <p dir="auto">{entry.comment}</p>}
                </div>
              ))}
            </div>
          ) : (
            <p className="review-empty">{t("No reviews yet")}</p>
          )}
        </>
      )}
    </div>
  );
}
