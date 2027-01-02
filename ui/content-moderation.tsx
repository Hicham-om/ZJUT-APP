import { useState } from "react";

export type ModerationTarget =
  | {
      kind: "game" | "post" | "listing" | "social" | "study";
      id: number;
      label: string;
    }
  | { username: string; label: string; publishingUntil?: number | null };

export const reasons = [
  "Spam",
  "Inappropriate content",
  "Harassment",
  "Scam",
  "Other",
];

export function ContentModeration({
  target,
  busy,
  t,
  submit,
}: {
  target: ModerationTarget;
  busy: boolean;
  t: (label: string) => string;
  submit: (data: FormData) => void;
}) {
  const content = "kind" in target;
  const [operation, setOperation] = useState(content ? "remove" : "pause");
  const choices = content
    ? [
        ["remove", "Remove post"],
        ["pause", "Pause publishing"],
        ["both", "Remove post and pause publishing"],
      ]
    : [
        ["pause", "Pause publishing"],
        ...(target.publishingUntil ? [["lift", "Lift publishing pause"]] : []),
      ];
  return (
    <form
      className="stack"
      onSubmit={(event) => {
        event.preventDefault();
        submit(new FormData(event.currentTarget));
      }}
    >
      <strong dir="auto">{target.label}</strong>
      <label>
        {t("Actions")}
        <select
          name="operation"
          value={operation}
          onChange={(event) => setOperation(event.target.value)}
        >
          {choices.map(([key, title]) => (
            <option key={key} value={key}>
              {t(title)}
            </option>
          ))}
        </select>
      </label>
      {(operation === "remove" || operation === "both") && (
        <small>{t("This removes the post for everyone.")}</small>
      )}
      {(operation === "pause" || operation === "both") && (
        <div className="pair">
          <label>
            {t("Duration")}
            <input
              name="duration"
              type="number"
              required
              min={1}
              max={1000000}
              defaultValue={5}
            />
          </label>
          <label>
            {t("Time unit")}
            <select name="unit" defaultValue="minutes">
              <option value="minutes">{t("Minutes")}</option>
              <option value="hours">{t("Hours")}</option>
              <option value="days">{t("Days")}</option>
            </select>
          </label>
        </div>
      )}
      <label>
        {t("Category")}
        <select name="category" defaultValue="Other">
          {reasons.map((reason) => (
            <option key={reason} value={reason}>
              {t(reason)}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t("Reason")}
        <textarea name="reason" dir="auto" required maxLength={160} rows={3} />
      </label>
      <button className="primary" disabled={busy}>
        {t("Apply moderation")}
      </button>
    </form>
  );
}
