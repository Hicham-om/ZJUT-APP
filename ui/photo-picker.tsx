import { useEffect, useId, useRef, useState } from "react";
import { ImagePlus, X } from "lucide-react";

export function PhotoPicker({
  label,
  t,
  required = false,
  disabled = false,
}: {
  label: string;
  t: (label: string) => string;
  required?: boolean;
  disabled?: boolean;
}) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [fileName, setFileName] = useState("");

  useEffect(() => {
    const form = input.current?.form;
    const reset = () => setFileName("");
    form?.addEventListener("reset", reset);
    return () => form?.removeEventListener("reset", reset);
  }, []);

  return (
    <div className="photo-picker">
      <label className="photo-picker-control" htmlFor={id}>
        <input
          ref={input}
          id={id}
          type="file"
          name="photo"
          accept="image/jpeg,image/png,image/webp"
          required={required}
          disabled={disabled}
          aria-label={t(label)}
          aria-describedby={id + "-hint"}
          onChange={(event) =>
            setFileName(event.currentTarget.files?.[0]?.name || "")
          }
        />
        <span className="photo-picker-icon">
          <ImagePlus aria-hidden="true" />
        </span>
        <span className="photo-picker-description">
          <strong>{t(label)}</strong>
          <small id={id + "-hint"} aria-live="polite">
            {fileName ? <bdi>{fileName}</bdi> : t("JPG, PNG or WebP")}
          </small>
        </span>
        <span className="photo-picker-action" aria-hidden="true">
          {t(fileName ? "Replace photo" : "Choose photo")}
        </span>
      </label>
      {fileName && (
        <button
          className="round photo-picker-clear"
          type="button"
          aria-label={t("Clear selected photo")}
          title={t("Clear selected photo")}
          disabled={disabled}
          onClick={() => {
            if (!input.current) return;
            input.current.value = "";
            input.current.dispatchEvent(new Event("change", { bubbles: true }));
            input.current.focus();
          }}
        >
          <X aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
