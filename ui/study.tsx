import { useEffect, useState, useRef } from "react";
import {
  ArrowLeft,
  CalendarDays,
  BookOpen,
  ClipboardList,
  MessagesSquare,
  ChevronLeft,
  ChevronRight,
  Download,
  Flag,
  Send,
  CheckCircle2,
  Clock3,
  GraduationCap,
  MapPin,
  ArrowUpRight,
  MessageCircle,
} from "lucide-react";

type Course = {
  code: string;
  title: string;
  concept: string;
  example: string;
  homework: string;
  question: string;
  choices: string[];
  choice?: number | null;
  passed?: boolean;
  answer?: string;
  submitted?: number;
  due: number;
};
type StudyData = {
  major: string;
  degree: string;
  courses: Course[];
  meetings: [number, number, string, string, string][];
  degrees: string[];
  programs: Record<string, Record<string, string[]>>;
};
type Post = {
  id: number;
  body: string;
  name: string;
  major: string;
  degree: string;
  mine: boolean;
  demo: number;
  created: number;
};
type Thread = Post & { replies: Post[] };
type Props = {
  t: (key: string) => string;
  api: <T>(
    path: string,
    data?: FormData | Record<string, string>,
    requestId?: string,
  ) => Promise<T>;
  lang: string;
  campus: string;
  report: (id: number) => void;
};
const sections = [
  ["Schedule", CalendarDays],
  ["Courses", BookOpen],
  ["Homework", ClipboardList],
  ["Study Help", MessagesSquare],
] as const;
const covers = {
  Schedule: "campus",
  Courses: "shelves",
  Homework: "desk",
  "Study Help": "help",
};
const photo = (key: string) => "/static/study/" + key + ".webp";
type Section = (typeof sections)[number][0];
const tabs = ["Resources", "Homework", "Practice test"] as const;
type Tab = (typeof tabs)[number];
const china = { timeZone: "Asia/Shanghai" } as const;

export function StudyPage({ api, t, lang, campus, report }: Props) {
  const [data, setData] = useState<StudyData>();
  const [error, setError] = useState("");
  const [section, setSection] = useState<Section>("Schedule");
  const [code, setCode] = useState("");
  const [tab, setTab] = useState<Tab>("Resources");
  const [week, setWeek] = useState(0);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [dirty, setDirty] = useState(false);
  const selected = data?.courses.find((c) => c.code === code);
  useEffect(() => {
    let active = true;
    api<StudyData>("study")
      .then((d) => {
        if (active) setData(d);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [api]);
  function change(view: Section, course = "", part: Tab = "Resources") {
    if (dirty && !window.confirm(t("Discard unsaved changes?"))) return;
    setDirty(false);
    setNotice("");
    setError("");
    setSection(view);
    setCode(course);
    setTab(part);
    window.scrollTo(0, 0);
  }
  async function save(form: HTMLFormElement, operation: string) {
    if (busy) return;
    const values = new FormData(form);
    values.set("operation", operation);
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api("study/" + code + "/work", values);
      setData(await api<StudyData>("study"));
      setDirty(false);
      setNotice(
        operation === "submit"
          ? "Submitted"
          : operation === "draft"
            ? "Draft saved"
            : "",
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Try again");
    } finally {
      setBusy(false);
    }
  }
  const formatDate = (seconds: number) =>
    new Date(seconds * 1000).toLocaleDateString(lang, {
      ...china,
      month: "short",
      day: "numeric",
    });
  const today = new Date(Date.now() + 8 * 3600 * 1000);
  const monday = Date.UTC(
    today.getUTCFullYear(),
    today.getUTCMonth(),
    today.getUTCDate() - ((today.getUTCDay() + 6) % 7) + 7 * week,
  );
  const days = Array.from(
    { length: 5 },
    (_, i) => new Date(monday + i * 86400000),
  );
  function assignments(courses: Course[], compact = false) {
    return (
      <div className={compact ? "work-list compact-work" : "work-list"}>
        {courses.map((c, index) => (
          <button
            key={c.code}
            className={"course-" + index}
            onClick={() => change("Courses", c.code, "Homework")}
          >
            {!compact && <img src={photo(c.code)} alt="" />}
            <span className="task-info">
              <strong>{t(c.title)}</strong>
              {!compact && <span className="task-copy">{c.homework}</span>}
              <span
                className={
                  "task-status" +
                  (c.submitted
                    ? " complete"
                    : c.due * 1000 < Date.now()
                      ? " late"
                      : "")
                }
              >
                {c.submitted ? <CheckCircle2 /> : <Clock3 />}
                {c.submitted
                  ? t("Submitted") + " · " + formatDate(c.submitted)
                  : t(c.due * 1000 < Date.now() ? "Overdue" : "Due") +
                    " " +
                    formatDate(c.due)}
                {!compact &&
                  !c.submitted &&
                  c.answer &&
                  " · " + t("In progress")}
              </span>
            </span>
            <ChevronRight />
          </button>
        ))}
      </div>
    );
  }
  if (!data)
    return (
      <main className="wrap study">
        <p role="status">{t(error || "Loading")}</p>
      </main>
    );
  const completed = data.courses.filter((course) => course.submitted).length;
  return (
    <main className="wrap study" data-view={section}>
      <div className="study-heading">
        <div className="study-intro">
          <p>
            <GraduationCap />
            {t("Study Mode")} · {t("Demo academic records")}
          </p>
          <h1>{t(selected?.title || section)}</h1>
          <div className="program-line">
            {t(data.major)} · {t(data.degree)} · {t(campus)}
          </div>
        </div>
        <img
          key={selected?.code || section}
          src={photo(selected?.code || covers[section])}
          alt=""
        />
      </div>
      <div className="study-tabs">
        {sections.map(([label, Icon]) => (
          <button
            key={label}
            aria-pressed={section === label}
            disabled={busy}
            onClick={() => change(label)}
          >
            <Icon />
            {t(label)}
          </button>
        ))}
      </div>
      {error && (
        <p className="error" role="alert">
          {t(error)}
        </p>
      )}
      {section === "Schedule" && (
        <>
          <div className="week-tools">
            <h2>
              {formatDate(monday / 1000)} –{" "}
              {formatDate(monday / 1000 + 4 * 86400)}
            </h2>
            <button className="outline" onClick={() => setWeek(0)}>
              {t("Today")}
            </button>
            <button
              className="round"
              aria-label={t("Previous")}
              onClick={() => setWeek(week - 1)}
            >
              <ChevronLeft />
            </button>
            <button
              className="round"
              aria-label={t("Next")}
              onClick={() => setWeek(week + 1)}
            >
              <ChevronRight />
            </button>
          </div>
          <div className="study-layout">
            <div className="timetable">
              {days.map((day, i) => (
                <div
                  key={i}
                  className={
                    week === 0 && today.getUTCDay() === i + 1
                      ? "current-day"
                      : ""
                  }
                >
                  <h3>
                    <span>
                      {day.toLocaleDateString(lang, {
                        ...china,
                        weekday: "long",
                      })}
                    </span>
                    <b>
                      {day.toLocaleDateString(lang, {
                        ...china,
                        day: "numeric",
                      })}
                    </b>
                  </h3>
                  {data.meetings
                    .filter((m) => m[1] === i)
                    .map(([index, dayIndex, start, end, room]) => {
                      const c = data.courses[index];
                      return (
                        <button
                          key={dayIndex}
                          className={"class-meeting course-" + index}
                          onClick={() => change("Courses", c.code)}
                        >
                          <img
                            src={photo(
                              c.code === "SE201" && room === "Lab 3"
                                ? "coding"
                                : c.code,
                            )}
                            alt=""
                          />
                          <span className="meeting-info">
                            <bdi>
                              <Clock3 />
                              {start} – {end}
                            </bdi>
                            <strong>{t(c.title)}</strong>
                            <small>
                              <MapPin />
                              {room} · {c.code}
                            </small>
                          </span>
                        </button>
                      );
                    })}
                </div>
              ))}
            </div>
            <aside>
              <div className="assignment-heading">
                <h2>{t("Homework")}</h2>
                <button className="plain" onClick={() => change("Homework")}>
                  {t("View all")}
                  <ChevronRight />
                </button>
              </div>
              {assignments(data.courses, true)}
            </aside>
          </div>
        </>
      )}
      {section === "Homework" && (
        <>
          <div className="assignment-heading">
            <h2>{t("Assignments")}</h2>
            <div className="task-progress">
              <progress
                max={data.courses.length}
                value={completed}
                aria-label={t("Submitted assignments")}
              />
              {completed} / {data.courses.length} {t("Submitted")}
            </div>
          </div>
          {assignments(data.courses)}
        </>
      )}
      {section === "Courses" && !selected && (
        <div className="course-list">
          {data.courses.map((c, i) => (
            <button
              key={c.code}
              className={"course-" + i}
              onClick={() => change("Courses", c.code)}
            >
              <img src={photo(c.code)} alt="" />
              <span className="course-label">
                <bdi>{c.code}</bdi>
                <strong>{t(c.title)}</strong>
                <span className="open-course">
                  {t("Open course")}
                  <ArrowUpRight />
                </span>
              </span>
            </button>
          ))}
        </div>
      )}
      {selected && (
        <div className="study-paper">
          <div className="course-tools">
            <button
              className="plain"
              disabled={busy}
              onClick={() => change("Courses")}
            >
              <ArrowLeft />
              {t("Courses")}
            </button>
            {tabs.map((part) => (
              <button
                key={part}
                disabled={busy}
                aria-pressed={tab === part}
                onClick={() => change("Courses", code, part)}
              >
                {t(part)}
              </button>
            ))}
          </div>
          {tab === "Resources" && (
            <div className="lesson">
              <h2>{t(selected.title)}</h2>
              <p>{selected.concept}</p>
              <h3>{t("Worked example")}</h3>
              <p>{selected.example}</p>
              <a
                className="slide-link"
                href={"/api/study/" + code + "/slides"}
                download
              >
                <Download />
                {t("Download PowerPoint")} · {code}
              </a>
            </div>
          )}
          {tab === "Homework" && (
            <form
              className="lesson stack"
              key={code}
              onSubmit={(e) => {
                e.preventDefault();
                const submitter = (e.nativeEvent as SubmitEvent)
                  .submitter as HTMLButtonElement;
                if (
                  submitter.value === "submit" &&
                  !confirm(t("Submit this answer as final?"))
                )
                  return;
                save(e.currentTarget, submitter.value);
              }}
            >
              <strong>
                {t("Due")} {formatDate(selected.due)}
              </strong>
              <p>{selected.homework}</p>
              <label>
                {t("Your answer")}
                <textarea
                  name="answer"
                  dir="auto"
                  rows={7}
                  maxLength={6000}
                  required
                  disabled={busy}
                  defaultValue={selected.answer}
                  readOnly={!!selected.submitted}
                  onChange={() => {
                    setDirty(true);
                    setNotice("");
                  }}
                />
              </label>
              {selected.submitted ? (
                <strong className="complete">
                  {t("Submitted")} ·{" "}
                  {new Date(selected.submitted * 1000).toLocaleString(
                    lang,
                    china,
                  )}
                </strong>
              ) : (
                <div className="row">
                  <button
                    className="outline"
                    value="draft"
                    disabled={busy}
                    formNoValidate
                  >
                    {t("Save draft")}
                  </button>
                  <button className="primary" value="submit" disabled={busy}>
                    {t("Submit homework")}
                  </button>
                </div>
              )}
              {notice === "Draft saved" && <p role="status">{t(notice)}</p>}
            </form>
          )}
          {tab === "Practice test" && (
            <form
              className="lesson stack"
              key={code}
              onSubmit={(e) => {
                e.preventDefault();
                save(e.currentTarget, "quiz");
              }}
            >
              <h2>{selected.question}</h2>
              {selected.choices.map((answer, i) => (
                <label className="quiz-answer" key={answer}>
                  <input
                    name="choice"
                    type="radio"
                    value={i}
                    required
                    defaultChecked={selected.choice === i}
                    onChange={() => setDirty(true)}
                  />
                  {answer}
                </label>
              ))}
              <button className="primary" disabled={busy}>
                {t("Check answer")}
              </button>
              {!dirty && selected.passed !== undefined && (
                <strong role="status">
                  {t(selected.passed ? "Correct" : "Try again")}
                </strong>
              )}
            </form>
          )}
        </div>
      )}
      {section === "Study Help" && (
        <Help {...{ api, t, lang, campus, report, data }} />
      )}
    </main>
  );
}

function Help({ t, api, lang, report, data }: Props & { data: StudyData }) {
  const [field, setField] = useState(""),
    [major, setMajor] = useState(""),
    [degree, setDegree] = useState("");
  const [posts, setPosts] = useState<Thread[]>([]);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);
  const [busy, setBusy] = useState(false);
  const ids = useRef(new WeakMap<HTMLFormElement, string>());
  useEffect(() => {
    let alive = true;
    async function load() {
      try {
        const response = await api<{ threads: Thread[] }>(
          "study/help?" + new URLSearchParams({ field, major, degree }),
        );
        if (alive) setPosts(response.threads);
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : "Try again");
      }
    }
    load();
    const timer = setInterval(load, 10000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [field, major, degree, version, api]);
  async function send(form: HTMLFormElement) {
    if (busy) return;
    setBusy(true);
    setError("");
    const id = ids.current.get(form) || crypto.randomUUID();
    ids.current.set(form, id);
    try {
      await api("study/help", new FormData(form), id).catch((e) => {
        if (e.message !== "Already submitted") throw e;
      });
      if (!form.elements.namedItem("parent")) {
        setField("");
        setMajor("");
        setDegree("");
      }
      ids.current.delete(form);
      form.reset();
      setVersion((v) => v + 1);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Try again");
    } finally {
      setBusy(false);
    }
  }
  function message(post: Post) {
    return (
      <div className="help-message" key={post.id}>
        <div>
          <span className="study-avatar" aria-hidden="true">
            {post.name
              .trim()
              .split(/\s+/)
              .slice(0, 2)
              .map((n) => Array.from(n)[0])
              .join("")}
          </span>
          <strong>{post.name}</strong>
          {!!post.demo && (
            <span className="sample-label">{t("Demo discussion")}</span>
          )}
          <small>
            {t(post.major)} · {t(post.degree)} ·{" "}
            {new Date(post.created * 1000).toLocaleDateString(lang, china)}
          </small>
          {!post.mine && (
            <button className="plain" onClick={() => report(post.id)}>
              <Flag />
              {t("Report post")}
            </button>
          )}
        </div>
        <p dir="auto">{post.body}</p>
      </div>
    );
  }
  function filter(
    label: string,
    options: string[],
    selected: string,
    choose: (next: string) => void,
  ) {
    return (
      <select
        aria-label={t(label)}
        value={selected}
        onChange={(e) => choose(e.target.value)}
      >
        <option value="">{t(label)}</option>
        {options.map((x) => (
          <option key={x} value={x}>
            {t(x)}
          </option>
        ))}
      </select>
    );
  }
  return (
    <div className="study-help">
      <form
        className="study-paper stack"
        onChange={(e) => ids.current.delete(e.currentTarget)}
        onSubmit={(e) => {
          e.preventDefault();
          send(e.currentTarget);
        }}
      >
        <label>
          <span className="ask-heading">
            <MessageCircle />
            {t("Ask a study question")}
          </span>
          <textarea
            name="body"
            disabled={busy}
            required
            maxLength={1500}
            rows={4}
            dir="auto"
          />
        </label>
        <button className="primary" disabled={busy}>
          <Send />
          {t("Post question")}
        </button>
      </form>
      <div>
        <div className="help-filters">
          {filter("All fields", Object.keys(data.programs), field, (f) => {
            setField(f);
            setMajor("");
          })}
          {filter(
            "All majors",
            Object.values(
              field ? [data.programs[field]] : data.programs,
            ).flatMap((group) => Object.keys(group)),
            major,
            setMajor,
          )}
          {filter("All degrees", data.degrees, degree, setDegree)}
        </div>
        {error && (
          <p className="error" role="alert">
            {t(error)}
          </p>
        )}
        {!posts.length && (
          <p className="admin-empty">{t("No questions yet")}</p>
        )}
        {posts.map((p) => (
          <div className={"study-paper thread course-" + (p.id % 4)} key={p.id}>
            {message(p)}
            {p.replies.map(message)}
            <form
              className="row"
              onChange={(e) => ids.current.delete(e.currentTarget)}
              onSubmit={(e) => {
                e.preventDefault();
                send(e.currentTarget);
              }}
            >
              <input type="hidden" name="parent" value={p.id} />
              <input
                name="body"
                disabled={busy}
                dir="auto"
                required
                maxLength={1500}
                aria-label={t("Reply")}
                placeholder={t("Reply")}
              />
              <button className="plain" disabled={busy}>
                <Send />
                {t("Send")}
              </button>
            </form>
          </div>
        ))}
      </div>
    </div>
  );
}
