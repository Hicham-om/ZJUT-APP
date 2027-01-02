import { useEffect, useRef, useState } from "react";
import {
  Ellipsis,
  Maximize,
  Minimize,
  Presentation,
  AppWindow,
  KeyRound,
} from "lucide-react";

export function WindowControls({
  t,
  onError,
}: {
  t: (key: string) => string;
  onError: (error: unknown) => void;
}) {
  const [fullscreen, setFullscreen] = useState(
    document.body.dataset.fullscreen === "true",
  );
  const [expanded, setExpanded] = useState(false);
  const menu = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const demo = document.body.dataset.classroom === "true";
  const title = t(fullscreen ? "Exit full screen" : "Full screen");
  useEffect(() => {
    const sync = () =>
      setFullscreen(document.body.dataset.fullscreen === "true");
    window.addEventListener("zjut-fullscreen", sync);
    return () => window.removeEventListener("zjut-fullscreen", sync);
  }, []);
  useEffect(() => {
    if (!expanded) return;
    function closeOutside(event: PointerEvent) {
      if (!menu.current?.contains(event.target as Node)) setExpanded(false);
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setExpanded(false);
        trigger.current?.focus();
      }
    }
    document.addEventListener("pointerdown", closeOutside);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("keydown", onKey);
    };
  }, [expanded]);
  async function invoke(command: "switch" | "accounts" | "fullscreen") {
    setExpanded(false);
    try {
      const response = await fetch("/desktop/" + command, {
        method: "POST",
        headers: { "X-ZJUT-Request": "1" },
      });
      if (!response.ok) throw new Error("Try again");
    } catch {
      onError(new Error("Try again"));
    }
  }
  return (
    <div className="window-controls">
      <button
        className="round expand-window"
        aria-label={title}
        title={title + " (F11)"}
        aria-keyshortcuts="F11"
        onClick={() => invoke("fullscreen")}
      >
        {fullscreen ? <Minimize /> : <Maximize />}
      </button>
      <div
        className="window-options"
        ref={menu}
        onBlur={(e) => {
          if (!e.currentTarget.contains(e.relatedTarget)) setExpanded(false);
        }}
      >
        <button
          className="round"
          ref={trigger}
          aria-label={t("App options")}
          aria-expanded={expanded}
          title={t("App options")}
          onClick={() => setExpanded(!expanded)}
        >
          <Ellipsis />
        </button>
        {expanded && (
          <div className="window-menu">
            <button onClick={() => invoke("fullscreen")}>
              {fullscreen ? <Minimize /> : <Maximize />}
              {title}
              <kbd>F11</kbd>
            </button>
            {demo && (
              <button onClick={() => invoke("accounts")}>
                <KeyRound />
                {t("Demo sign-in details")}
              </button>
            )}
            <button onClick={() => invoke("switch")}>
              {demo ? <AppWindow /> : <Presentation />}
              {t(demo ? "Switch to regular app" : "Switch to Classroom demo")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
