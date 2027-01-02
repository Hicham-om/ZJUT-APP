import React, {
  useState as state,
  useEffect as effect,
  useRef as ref,
} from "react";
import { createRoot } from "react-dom/client";
import {
  Trophy,
  Flag,
  GraduationCap,
  Search,
  ShoppingBag,
  Globe2,
  Bell,
  MessageCircle,
  Plus,
  Shuffle,
  UserRound,
  MapPin,
  CalendarDays,
  UsersRound,
  Bookmark,
  X,
  ChevronDown,
  Send,
  ArrowLeft,
  Camera,
  Check,
  Clock3,
  Trash2,
  LogOut,
  ChevronRight,
  SlidersHorizontal,
  LayoutGrid,
  ArrowDownWideNarrow,
  ShieldCheck,
  Snowflake,
  Sun,
  Leaf,
  Flower2,
  LifeBuoy,
  Star,
} from "lucide-react";
import { languages, names, translator } from "./i18n";
import { StudentReviews, type ReviewKind } from "./reviews";
import {
  StudentBadge,
  VerificationQueue,
  type VerificationTicket,
} from "./verification";
import { WindowControls } from "./window-controls";
import { StudyPage } from "./study";
import { Reports, ReportForm, type ReportKind } from "./reports";
import { SocialPage } from "./social";
import { PhotoPicker } from "./photo-picker";
import { ContentModeration, type ModerationTarget } from "./content-moderation";

type Kind = "game" | "post" | "listing";
type Game = {
  id: number;
  sport: string;
  campus: string;
  start: number;
  finish: number;
  level: string;
  initial: number;
  occupied: number;
  capacity: number;
  location: string;
  notes: string;
  mine: boolean;
  joined: boolean;
  matched: boolean;
  sample: number;
  cancelled: boolean;
  name: string;
  verified: number;
};
type Item = {
  id: number;
  title: string;
  sample: number;
  kind: string;
  location: string;
  campus: string;
  has_photo: boolean;
  saved: boolean;
  created: number;
  resolved: boolean;
  sold: boolean;
  mine: boolean;
  category: string;
  description: string;
  contact: string;
  event_date: string;
  condition: string;
  price_fen: number;
  name: string;
  verified: number;
};
type Room = {
  id: number;
  kind: string;
  title: string;
  target: number;
  name: string;
  preview: string;
  unread: boolean;
  latest: number;
  price_fen: number | null;
  sold: boolean;
  report_kind: string | null;
  resolved: boolean;
  initiator: boolean;
  verified: number;
};
type Member = {
  username: string;
  name: string;
  campus: string;
  role: string;
  banned: number;
  verified: number;
  publishing_until?: number | null;
};
type Directory = {
  page: number;
  pages: number;
  total: number;
  tickets: {
    id: number;
    student: string;
    holder?: string;
    contact: string;
    detail: string;
    created: number;
  }[];
  users: Member[];
  verifications: VerificationTicket[];
  history: {
    actor: string;
    target: string;
    action: string;
    reason: string;
    created: number;
  }[];
};
const adminTabs = [
  "Accounts",
  "ID requests",
  "Student verification",
  "Reported posts",
  "Recent changes",
] as const;
type Hub = {
  visibility_revision?: number;
  user?: {
    name: string;
    campus: string;
    student: string;
    role: string;
    verification: "unverified" | "pending" | "approved" | "rejected";
    verified: number;
    publishing_pause?: { until: number; reason: string } | null;
  };
  games: Game[];
  listings: Item[];
  requests: Game[];
  rooms: Room[];
  alerts: {
    id: number;
    kind: Kind | "notice" | "flag";
    label: string;
    target: number;
    event: string;
    seen: boolean;
    created: number;
  }[];
};
type Message = {
  id: number;
  body: string;
  name: string;
  mine: boolean;
  created: number;
  verified?: number;
};
type Modal = { name: string; id?: number; item?: Item };
type Data = Record<string, string> | FormData;
const campuses = ["Pingfeng", "Zhaohui", "Moganshan"];
const sports = [
  "Football",
  "Basketball",
  "Badminton",
  "Table tennis",
  "Volleyball",
  "Chess",
  "Running",
  "Gaming",
];
const levels = ["Any level", "Beginner", "Intermediate", "Advanced"];
const goods = [
  "Bikes",
  "Books",
  "Electronics",
  "Dorm",
  "Sports",
  "Clothing",
  "Other",
];
const lostCategories = [
  "Electronics",
  "Bags",
  "Keys",
  "Wallets & cards",
  "Bottles",
  "Accessories",
  "Clothing",
  "Books",
  "Other",
];
const sections = [
  ["game", "Play Together", Trophy],
  ["post", "Lost & Found", Search],
  ["listing", "Marketplace", ShoppingBag],
] as const;
const day = (value = Date.now()) =>
  new Date(value + 28800000).toISOString().slice(0, 10);
const now = () => Math.floor(Date.now() / 1000);
const money = (fen: number) => "¥" + (fen / 100).toFixed(fen % 100 ? 2 : 0);
const photo = (n: number) => "/static/photos/" + n + ".jpg";
async function api<T = unknown>(
  path: string,
  data?: Data,
  requestId?: string,
): Promise<T> {
  const options: RequestInit = data
    ? {
        method: "POST",
        headers: {
          "X-ZJUT-Request": "1",
          ...(requestId ? { "X-ZJUT-Request-ID": requestId } : {}),
        },
        body: data instanceof FormData ? data : new URLSearchParams(data),
      }
    : {};
  const res = await fetch("/api/" + path, options);
  const result = await res.json().catch(() => ({ error: "Try again" }));
  if (!res.ok) {
    if (res.status === 429 && Number.isInteger(result.retry_after)) {
      const translate = translator(document.documentElement.lang);
      throw Error(
        translate(result.error).replace(
          "{seconds}",
          String(result.retry_after),
        ),
      );
    }
    throw Error(result.error || "Try again");
  }
  return result;
}
function App() {
  const themes = ["Automatic", "Winter", "Spring", "Summer", "Autumn"];
  const [theme, chooseTheme] = state(
    document.cookie.match(/(?:^|; )zjut_theme=([A-Za-z]+)/)?.[1] || "Automatic",
  );
  const season =
    theme === "Automatic"
      ? themes[
          1 +
            Math.floor(
              ((new Date(Date.now() + 28800000).getUTCMonth() + 1) % 12) / 3,
            )
        ]
      : theme;
  const SeasonIcon =
    (
      {
        Winter: Snowflake,
        Spring: Flower2,
        Summer: Sun,
        Autumn: Leaf,
      } as Record<string, typeof Sun>
    )[season] || Leaf;
  effect(() => {
    document.documentElement.dataset.season = season;
    document.cookie =
      "zjut_theme=" + theme + "; Path=/; Max-Age=31536000; SameSite=Strict";
  }, [theme, season]);
  const [lang, setLang] = state(
      document.cookie.match(/(?:^|; )zjut_lang=([a-zA-Z-]+)/)?.[1] ||
        localStorage.getItem("zut-language") ||
        "en",
    ),
    t = translator(lang);
  const [hub, setHub] = state<Hub>({
    games: [],
    listings: [],
    requests: [],
    rooms: [],
    alerts: [],
  });
  const { user, games, listings, rooms, alerts, requests } = hub;
  const staff = user?.role === "Founder" || user?.role === "Admin";
  const [studyOpen, setStudyOpen] = state(false);
  const studying = !!user?.verified && studyOpen;
  const [reportTarget, setReportTarget] = state<{
    kind: ReportKind;
    id: number;
  }>();
  const [reportFocus, setReportFocus] = state<number>();
  function report(kind: ReportKind, id: number) {
    setReportTarget({ kind, id });
    open("Report post");
  }
  function reportButton(kind: ReportKind, id: number) {
    return (
      <button className="outline" onClick={() => report(kind, id)}>
        <Flag />
        {t("Report post")}
      </button>
    );
  }
  function runStudyAfterLogin() {
    refresh()
      .then((result) => {
        if (result.user?.verified) {
          setSocialOpen(false);
          setStudyOpen(true);
          window.scrollTo(0, 0);
        } else if (result.user) open("Verify student ID");
      })
      .catch(failure);
  }
  function switchMode() {
    if (studying) {
      navigate("game");
      return;
    }
    if (!user) {
      pending.current = () => {
        runStudyAfterLogin();
      };
      open("Sign in");
      return;
    }
    if (!user.verified) {
      open("Verify student ID");
      return;
    }
    close();
    setAdminOpen(false);
    setSocialOpen(false);
    setStudyOpen(true);
    window.scrollTo(0, 0);
  }
  const [adminOpen, setAdminOpen] = state(false),
    [socialOpen, setSocialOpen] = state(false),
    [socialRevision, setSocialRevision] = state(0),
    [moderationTarget, setModerationTarget] = state<ModerationTarget | null>(
      null,
    ),
    [adminTab, setAdminTab] = state<(typeof adminTabs)[number]>("Accounts"),
    [adminPage, setAdminPage] = state(1),
    [directory, setDirectory] = state<Directory | null>(null),
    [directoryError, setDirectoryError] = state(""),
    [directoryVersion, setDirectoryVersion] = state(0),
    [term, setTerm] = state(""),
    [review, setReview] = state<{ member: Member; act: string } | null>(null);
  function dashboard() {
    setStudyOpen(false);
    close();
    setSocialOpen(false);
    if (!adminOpen) {
      setAdminOpen(true);
      setAdminTab("Accounts");
      setAdminPage(1);
      setTerm("");
      setReview(null);
      window.scrollTo(0, 0);
    }
  }
  function reloadDirectory() {
    setDirectory(null);
    setDirectoryError("");
    setDirectoryVersion((version) => version + 1);
  }
  function changeAdminPage(next: number) {
    setDirectory(null);
    setDirectoryError("");
    setReview(null);
    setAdminPage(next);
    window.scrollTo(0, 0);
  }
  effect(() => {
    if (!staff || !adminOpen) return;
    let active = true;
    const handle = window.setTimeout(async () => {
      const args = new URLSearchParams({
        page: String(adminPage),
        q: term.trim(),
      });
      try {
        const result = await api<Directory>("admin?" + args);
        if (active) setDirectory(result);
      } catch (e) {
        if (active)
          setDirectoryError(e instanceof Error ? e.message : "Try again");
      }
    }, 160);
    return () => {
      active = false;
      window.clearTimeout(handle);
    };
  }, [staff, adminOpen, adminPage, term, directoryVersion, user?.student]);
  effect(() => {
    if (!staff) {
      setAdminOpen(false);
      setDirectory(null);
    }
  }, [staff]);
  const [page, setPage] = state<Kind>("game"),
    [tab, setTab] = state("browse"),
    [campus, setCampus] = state(""),
    [filter, setFilter] = state(""),
    [sort, setSort] = state("Newest first");
  effect(() => {
    document.documentElement.dataset.section = studying
      ? "study"
      : socialOpen
        ? "social"
        : adminOpen && staff
          ? "admin"
          : page;
  }, [page, socialOpen, adminOpen, staff, studying]);
  const [query, setQuery] = state(""),
    [kind, setKind] = state(""),
    [posts, setPosts] = state<Item[]>([]),
    [more, setMore] = state(false);
  const [modal, show] = state<Modal>({ name: "" }),
    [custom, setCustom] = state(false),
    [busy, setBusy] = state(false);
  const pending = ref<null | (() => void)>(null);
  const reviewBack = ref<Modal>({ name: "" });
  const submissionIds = ref(new WeakMap<HTMLFormElement, string>());
  const [error, setError] = state(""),
    [notice, notify] = state(""),
    [messages, setMessages] = state<Message[]>([]);
  const dialog = ref<HTMLDialogElement>(null),
    composer = ref<HTMLInputElement>(null),
    timer = ref<number>(0),
    seq = ref(0),
    hubSeq = ref(0);
  const game = page === "game",
    lost = page === "post",
    categories = game ? [...sports, "Other"] : lost ? lostCategories : goods;
  const name = modal.name;
  const selected = games.find((x) => x.id === modal.id);
  const currentRoom = rooms.find((x) => x.id === modal.id);
  const hasUnread = rooms.some((r) => r.unread);
  const unread = alerts.filter((a) => !a.seen).length;
  const defaultCampus = user?.campus || "Pingfeng";
  function clock(ts: number) {
    return new Date(ts * 1000).toLocaleTimeString(lang, {
      timeZone: "Asia/Shanghai",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
  }
  function date(ts: number) {
    const d = day(ts * 1000);
    return d === day()
      ? t("Today")
      : d === day(Date.now() + 86400000)
        ? t("Tomorrow")
        : new Date(ts * 1000).toLocaleDateString(lang, {
            month: "short",
            day: "numeric",
            timeZone: "Asia/Shanghai",
          });
  }
  function schedule(g: Game) {
    return (
      <>
        <CalendarDays />
        {date(g.start)} ·{" "}
        <bdi>
          {clock(g.start)} – {clock(g.finish)}
        </bdi>
      </>
    );
  }
  function say(s: string) {
    notify(s);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => notify(""), 3000);
  }
  function failure(e: unknown) {
    const s = e instanceof Error ? e.message : "Try again";
    setError(s);
    if (!dialog.current?.open) say(s);
  }
  async function refresh() {
    const id = ++hubSeq.current;
    const result = await api<Hub>("hub");
    if (id === hubSeq.current) {
      if (user && !result.user) location.reload();
      else setHub(result);
    }
    return result;
  }
  async function fetchPosts(append = false) {
    const id = ++seq.current;
    const p = new URLSearchParams({
      view: tab,
      campus,
      kind,
      category: filter,
      sort: sort === "Oldest first" ? "old" : "new",
      q: query,
      offset: String(append ? posts.length : 0),
    });
    const result = await api<{ posts: Item[]; more: boolean }>("posts?" + p);
    if (id === seq.current) {
      setPosts(append ? [...posts, ...result.posts] : result.posts);
      setMore(result.more);
    }
  }
  function open(n: string, id?: number, item?: Item) {
    setError("");
    setCustom(filter === "Other");
    setMessages([]);
    show({ name: n, id, item });
  }
  function openReviews(kind: ReviewKind, id: number) {
    reviewBack.current = modal;
    open(kind === "game" ? "Host reviews" : "Seller reviews", id);
  }
  function close() {
    dialog.current?.close();
    show({ name: "" });
    setError("");
  }
  function auth(fn: () => void) {
    if (!user) {
      pending.current = fn;
      open("Sign in");
    } else fn();
  }
  function reset() {
    setTab("browse");
    setQuery("");
    setFilter("");
    setKind("");
    setCampus("");
    setSort("Newest first");
  }
  function navigate(pg: Kind) {
    setStudyOpen(false);
    close();
    reset();
    setAdminOpen(false);
    setSocialOpen(false);
    setDirectory(null);
    setDirectoryError("");
    setPage(pg);
    window.scrollTo(0, 0);
  }
  function openSocial() {
    setStudyOpen(false);
    close();
    setAdminOpen(false);
    setDirectory(null);
    setSocialOpen(true);
    window.scrollTo(0, 0);
  }
  function openModeration(target: ModerationTarget) {
    setModerationTarget(target);
    open("Moderate post or account");
  }
  function run(task: () => Promise<unknown>) {
    if (busy) return;
    setBusy(true);
    setError("");
    task()
      .catch(failure)
      .finally(() => setBusy(false));
  }
  async function submitContent<T>(
    path: string,
    data: Data,
    target: HTMLFormElement,
  ) {
    const requestId = submissionIds.current.get(target) || crypto.randomUUID();
    submissionIds.current.set(target, requestId);
    try {
      return await api<T>(path, data, requestId);
    } catch (e) {
      // The server has already committed this submission. Refresh the visible data.
      if (!(e instanceof Error) || e.message !== "Already submitted") throw e;
    }
  }
  async function action(
    path: string,
    data: Data = {},
    stay = false,
    target?: HTMLFormElement,
  ) {
    if (target) await submitContent(path, data, target);
    else await api(path, data);
    await refresh();
    if (lost) await fetchPosts();
    if (!stay) {
      close();
      say("Done");
    }
  }
  function gameAction(g: Game, act: string) {
    if (["leave", "cancel"].includes(act) && !confirm(t("Are you sure?")))
      return;
    run(async () => {
      await action("games/" + g.id + "/" + act, {}, true);
      close();
      say(act === "join" ? "Spot confirmed" : "Done");
    });
  }
  async function viewItem(k: Kind, id: number) {
    setStudyOpen(false);
    if (k === "game") {
      if (!games.some((g) => g.id === id)) throw Error("No longer available");
      open(k, id);
      return;
    }
    const x =
      k === "post"
        ? await api<Item>("posts/" + id)
        : listings.find((x) => x.id === id);
    if (!x) throw Error("No longer available");
    open(k, id, x);
  }
  function contact(k: string, id: number) {
    run(async () => {
      const room = await api<{ id: number }>("contact/" + k + "/" + id, {});
      await refresh();
      open("room", room.id);
    });
  }
  effect(() => {
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.documentElement.lang = lang;
    localStorage.setItem("zut-language", lang);
    document.cookie =
      "zjut_lang=" + lang + "; Path=/; Max-Age=31536000; SameSite=Strict";
  }, [lang]);
  effect(() => {
    refresh().catch(failure);
    const handle = setInterval(() => {
      if (document.visibilityState === "visible" && user)
        refresh().catch(() => {});
    }, 4000);
    return () => clearInterval(handle);
  }, [user?.student]);
  effect(() => {
    if (!lost) return;
    const h = setTimeout(() => fetchPosts().catch(failure), 120);
    return () => {
      clearTimeout(h);
      seq.current++;
    };
  }, [
    page,
    tab,
    filter,
    query,
    campus,
    kind,
    sort,
    user?.student,
    hub.visibility_revision,
  ]);
  effect(() => {
    if (name !== "post" || !modal.id) return;
    let current = true;
    api<Item>("posts/" + modal.id)
      .then((item) => {
        if (current) show((previous) => ({ ...previous, item }));
      })
      .catch((failure) => {
        if (current) {
          close();
          say(failure.message);
        }
      });
    return () => {
      current = false;
    };
  }, [name, modal.id, hub.visibility_revision]);
  effect(() => {
    if (!name) return;
    dialog.current?.showModal();
    if (name === "room" || name === "preview") composer.current?.focus();
    if (dialog.current) dialog.current.scrollTop = 0;
    if (name === "Notifications" && unread)
      api("seen", { last: String(alerts[0].id) })
        .then(refresh)
        .catch(failure);
  }, [modal]);
  effect(() => {
    if (name !== "room") return;
    let active = true;
    const fetchChat = async () => {
      const path = "rooms/" + modal.id;
      const a = await api<{ messages: Message[] }>(path);
      if (!active) return;
      setMessages(a.messages);
      if (a.messages.length && currentRoom?.unread) {
        await api(path, { seen: String(a.messages.at(-1)!.id) });
        await refresh();
      }
    };
    fetchChat().catch(failure);
    return () => {
      active = false;
    };
  }, [
    modal,
    currentRoom?.latest,
    currentRoom?.unread,
    hub.visibility_revision,
  ]);
  effect(() => {
    const el = document.querySelector(".history");
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages.length]);

  const select = (
    label: string,
    options: string[],
    value: string,
    set: (v: string) => void,
    all = true,
  ) => (
    <label className="select" data-filtered={!!value && value !== label}>
      {label === "All campuses" ? (
        <MapPin />
      ) : label === "All sports" ? (
        <Trophy />
      ) : label === "All categories" ? (
        <LayoutGrid />
      ) : !all ? (
        <ArrowDownWideNarrow />
      ) : (
        <SlidersHorizontal />
      )}
      <select
        value={value}
        aria-label={t(label)}
        onChange={(e) => set(e.target.value)}
      >
        {all && <option value="">{t(label)}</option>}
        {options.map((x) => (
          <option key={x} value={x}>
            {t(x)}
          </option>
        ))}
      </select>
      <ChevronDown />
    </label>
  );
  function input(
    key: string,
    label: string,
    type = "text",
    def: string | number = "",
    props: React.InputHTMLAttributes<HTMLInputElement> = {},
  ) {
    return (
      <label>
        {t(label)}
        <input
          name={key}
          type={type}
          defaultValue={def}
          required
          maxLength={80}
          {...props}
        />
      </label>
    );
  }
  function choose(
    key: string,
    label: string,
    opts: string[],
    def?: string,
    cb?: (s: string) => void,
  ) {
    return (
      <label>
        {t(label)}
        <select
          name={key}
          defaultValue={def}
          onChange={(e) => cb?.(e.target.value)}
          required
        >
          {opts.map((s) => (
            <option value={s} key={s}>
              {t(s)}
            </option>
          ))}
        </select>
      </label>
    );
  }
  function form(
    label: string,
    children: React.ReactNode,
    submit: (data: FormData, target: HTMLFormElement) => Promise<unknown>,
  ) {
    return (
      <form
        className="stack"
        onChange={(e) => submissionIds.current.delete(e.currentTarget)}
        onSubmit={(e) => {
          e.preventDefault();
          const target = e.currentTarget;
          const data = new FormData(target);
          run(() => submit(data, target));
        }}
      >
        {children}
        <button className="primary" disabled={busy}>
          {t(label)}
        </button>
      </form>
    );
  }
  function account() {
    const signup = name === "Register",
      profile = name === "Profile";
    return (
      <>
        {form(
          profile ? "Save" : name,
          <>
            {profile ? (
              <div>
                <b>
                  <bdi>{user?.name}</bdi>
                  {!!user?.verified && (
                    <StudentBadge label={t("Verified student")} />
                  )}
                </b>
                <p>
                  <bdi>{user?.student}</bdi>
                  {" · "}
                  {t(user?.role || "Student")}
                </p>
              </div>
            ) : (
              <>
                <small>
                  {t("Sign in to see student posts and join games.")}
                </small>
                {input("username", "Student ID", "text", "", {
                  autoComplete: "username",
                  pattern: "[A-Za-z0-9]{4,24}",
                  dir: "ltr",
                  maxLength: 24,
                })}
                <small>
                  {t("4–24 letters or digits. Enrollment is not verified.")}
                </small>
                {input("password", "App password", "password", "", {
                  minLength: 8,
                  maxLength: 128,
                  placeholder: t("At least 8 characters"),
                  autoComplete: signup ? "new-password" : "current-password",
                })}
                <small>
                  {t(
                    "Create a separate password. Never use your university password.",
                  )}
                </small>
              </>
            )}
            {(signup || profile) && (
              <>
                {input("name", "Display name", "text", user?.name, {
                  maxLength: 40,
                })}
                {choose("campus", "Campus", campuses, defaultCampus)}
              </>
            )}
          </>,
          async (data) => {
            const resume = profile ? null : pending.current;
            await action(
              profile
                ? "profile"
                : signup
                  ? "account/register"
                  : "account/login",
              data,
            );
            pending.current = null;
            if (signup) {
              reset();
              open("Verify student ID");
            } else if (resume) resume();
            else if (!profile) reset();
          },
        )}
        <div className="prefs">
          {choose("theme", "Theme", themes, theme, chooseTheme)}
        </div>
        <button className="plain wide" onClick={() => open("Contact support")}>
          <LifeBuoy />
          {t("Contact support")}
        </button>
        {profile && (
          <>
            {!user?.verified && (
              <button
                className="plain wide"
                onClick={() => open("Verify student ID")}
              >
                <ShieldCheck />
                {t(
                  user?.verification === "pending"
                    ? "Verification pending"
                    : "Verify student ID",
                )}
              </button>
            )}
            {staff && (
              <button className="plain wide" onClick={dashboard}>
                <ShieldCheck />
                {t("Admin dashboard")}
              </button>
            )}
            <button
              className="plain wide"
              onClick={() => open("Change password")}
            >
              {t("Change password")}
            </button>
          </>
        )}
        {profile ? (
          <button
            className="plain wide"
            onClick={() =>
              run(async () => {
                await api("account/logout", {});
                location.reload();
              })
            }
          >
            <LogOut />
            {t("Sign out")}
          </button>
        ) : (
          <button
            className="plain wide"
            onClick={() => open(signup ? "Sign in" : "Register")}
          >
            {t(signup ? "Sign in" : "Register")}
          </button>
        )}
      </>
    );
  }
  function gameForm() {
    const solo = name === "Find a match";
    const dt = new Date(Date.now() + 28800000),
      hour = dt.getUTCHours();
    const start = hour >= 21 ? 17 : Math.max(9, hour + 1);
    const bookings = games.filter(
      (g) => !g.cancelled && (g.mine || g.joined) && g.finish > now(),
    );
    return form(
      solo ? "Start matching" : "Host a game",
      <>
        {solo && (
          <small>
            {t(
              "Choose when you’re free. We’ll notify you when a game fits your time, campus and level. You decide whether to join.",
            )}
          </small>
        )}
        <div className="pair">
          {choose(
            "sport",
            "Activity",
            [...sports, "Other"],
            filter || "Football",
            (s) => setCustom(s === "Other"),
          )}
          {choose("campus", "Campus", campuses, campus || defaultCampus)}
        </div>
        {custom && input("custom", "Activity", "text", "", { maxLength: 40 })}
        <div className="pair">
          {input(
            "date",
            "Date",
            "date",
            day(Date.now() + (hour >= 21 ? 86400000 : 0)),
            { min: day() },
          )}
          {choose("level", "Skill level", levels)}
        </div>
        <div className="pair">
          {input(
            "start",
            "Start",
            "time",
            String(start).padStart(2, "0") + ":00",
          )}
          {input("finish", "End", "time", start + (solo ? 2 : 1) + ":00")}
        </div>
        <small>{t("Times are in China Standard Time (UTC+8).")}</small>
        {solo && !!bookings.length && (
          <details className="booked-games">
            <summary>
              {t("Confirmed games")} ({bookings.length})
            </summary>
            {bookings.map((g) => (
              <p className="line" key={g.id}>
                {schedule(g)} · {t(g.sport)}
              </p>
            ))}
          </details>
        )}
        {!solo && (
          <>
            {input("location", "Location")}
            <div className="pair">
              {input("initial", "Already playing, including you", "number", 1, {
                min: 1,
                max: 99,
              })}
              {input("capacity", "Total players", "number", 10, {
                min: 2,
                max: 100,
              })}
            </div>
            {input("notes", "Notes (optional)", "text", "", {
              required: false,
              maxLength: 500,
            })}
          </>
        )}
      </>,
      async (data) => {
        if (data.get("sport") === "Other")
          data.set("sport", data.get("custom")!);
        await action("schedule/" + (solo ? "solo" : "game"), data);
        reset();
      },
    );
  }
  function studentVerification() {
    if (user?.verification === "pending") {
      return (
        <div className="stack">
          <p>{t("Your student card is waiting for staff review.")}</p>
          <button
            className="outline"
            disabled={busy}
            onClick={() => run(() => action("verification/withdraw"))}
          >
            {t("Withdraw request")}
          </button>
        </div>
      );
    }
    if (user?.verified) return <p>{t("Verified student")}</p>;
    return form(
      "Submit student card",
      <>
        {user?.verification === "rejected" && (
          <p>
            {t(
              "Staff could not verify your previous card. You can submit a clearer image.",
            )}
          </p>
        )}
        <p>
          {t(
            "Upload your university student card or student booklet. Keep your name and student ID visible and cover unrelated details.",
          )}
        </p>
        <small>
          {t(
            "Only staff can open the image. The app removes it from the review queue after a decision. This app stores data on this device.",
          )}
        </small>
        <PhotoPicker
          label="Student card image"
          t={t}
          required
          disabled={busy}
        />
      </>,
      async (data) => {
        await action("verification/submit", data, true);
        say("Verification pending");
      },
    );
  }
  function itemForm() {
    const x = modal.item,
      post = name === "report";
    return form(
      x ? "Save" : "Publish",
      <>
        {post &&
          choose(
            "kind",
            "Report an item",
            ["Lost", "Found"],
            x?.kind || kind || "Lost",
          )}
        {input("title", "Title", "text", x?.title, { maxLength: 70 })}
        <div className="pair">
          {choose(
            "category",
            "Category",
            post ? lostCategories : goods,
            x?.category || filter || undefined,
          )}
          {choose(
            "campus",
            "Campus",
            campuses,
            x?.campus || campus || defaultCampus,
          )}
        </div>
        <div className="pair">
          {post ? (
            <>
              {input("location", "Location", "text", x?.location)}
              {input("event_date", "Date", "date", x?.event_date || day(), {
                max: day(),
              })}
            </>
          ) : (
            <>
              {input(
                "price",
                "Price (CNY)",
                "number",
                x ? x.price_fen / 100 : "",
                { min: 0, max: 9999999.99, step: "0.01", dir: "ltr" },
              )}
              {choose(
                "condition",
                "Condition",
                ["Like new", "Good", "Fair"],
                x?.condition,
              )}
            </>
          )}
        </div>
        <label>
          {t("Description")}
          <textarea
            name="description"
            rows={3}
            required
            maxLength={1000}
            defaultValue={x?.description}
          />
        </label>
        <PhotoPicker label="Photo (optional)" t={t} disabled={busy} />
        {post && x?.has_photo ? (
          <label className="row">
            <input type="checkbox" name="remove" value="1" />
            {t("Remove photo")}
          </label>
        ) : null}
        {post && (
          <>
            {input(
              "contact",
              "Contact or pickup instructions",
              "text",
              x?.contact,
              { maxLength: 120, required: false },
            )}
            <small>
              {t("Optional. Students can message you privately here.")}{" "}
              {t("Visible to other accounts. Leave out student IDs.")}
            </small>
          </>
        )}
      </>,
      async (data, target) => {
        await action(
          (post ? "posts" : "listings") + (x ? "/" + x.id : ""),
          data,
          false,
          x ? undefined : target,
        );
        navigate(post ? "post" : "listing");
      },
    );
  }
  function gamePhoto(g: Game) {
    const n = sports.indexOf(g.sport);
    return n >= 0 ? (
      <img alt="" src={photo(n < 6 ? n + 1 : n + 16)} />
    ) : (
      <div className="placeholder">
        <Trophy />
      </div>
    );
  }
  function gameStatus(g: Game) {
    return t(
      g.cancelled
        ? "Game cancelled"
        : g.finish <= now()
          ? "Game finished"
          : g.start <= now()
            ? "Started"
            : g.mine
              ? "Hosting"
              : g.joined
                ? "Joined"
                : g.occupied >= g.capacity
                  ? "Full"
                  : g.matched
                    ? "Match found"
                    : g.level,
    );
  }
  function gameDetail(g: Game) {
    const team = rooms.find((r) => r.kind === "team" && r.target === g.id);
    return (
      <div className="stack">
        <div className="detailImg">{gamePhoto(g)}</div>
        <b>
          {gameStatus(g)} ·{" "}
          {t(g.level) === gameStatus(g) ? t("Players") : t(g.level)}{" "}
          <bdi>
            {g.occupied}/{g.capacity}
          </bdi>
        </b>
        <p className="line">{schedule(g)}</p>
        <p className="line">
          <MapPin />
          {t(g.location)} · {t(g.campus)}
        </p>
        {g.notes && <p dir="auto">{g.notes}</p>}
        {user && !g.mine && !g.sample && reportButton("game", g.id)}
        {g.sample ? (
          <>
            <small>{t("Fictional example for the class demo.")}</small>
            <button
              className="primary"
              onClick={() =>
                auth(() => {
                  setFilter(g.sport);
                  open("Host a game");
                })
              }
            >
              {t(user ? "Host a game" : "Sign in")}
            </button>
          </>
        ) : (
          <>
            <p className="line">
              <UserRound />
              {g.name}
              {!!g.verified && <StudentBadge label={t("Verified student")} />}
            </p>
            {user && (
              <button
                className="outline"
                onClick={() => openReviews("game", g.id)}
              >
                <Star />
                {t(
                  g.joined && !g.cancelled && g.finish <= now()
                    ? "Rate host"
                    : "Host reviews",
                )}
              </button>
            )}
            {staff && (
              <button
                className="outline"
                onClick={() =>
                  openModeration({ kind: "game", id: g.id, label: t(g.sport) })
                }
              >
                <ShieldCheck />
                {t("Moderate post")}
              </button>
            )}
            {team && (
              <button className="primary" onClick={() => open("room", team.id)}>
                <UsersRound />
                {t("Team chat")}
              </button>
            )}
            {!g.cancelled && (
              <>
                {!g.mine &&
                  !g.joined &&
                  g.occupied < g.capacity &&
                  g.start > now() && (
                    <>
                      {g.matched && (
                        <small>
                          {t("Confirm to reserve your spot for this time.")}
                        </small>
                      )}
                      <button
                        className="primary"
                        disabled={busy}
                        onClick={() => gameAction(g, "join")}
                      >
                        {t(g.matched ? "Confirm spot" : "Join game")}
                      </button>
                      {g.matched && (
                        <button
                          className="outline"
                          disabled={busy}
                          onClick={() => gameAction(g, "decline")}
                        >
                          {t("Decline invitation")}
                        </button>
                      )}
                    </>
                  )}
                {!g.mine && (
                  <button
                    className="outline"
                    onClick={() => contact("game", g.id)}
                  >
                    <MessageCircle />
                    {t("Message host")}
                  </button>
                )}
                {(g.mine || g.joined) && (
                  <button
                    className="danger"
                    onClick={() => gameAction(g, g.mine ? "cancel" : "leave")}
                  >
                    {t(g.mine ? "Cancel game" : "Leave game")}
                  </button>
                )}
              </>
            )}
          </>
        )}
      </div>
    );
  }
  function itemPhoto(x: Item, post: boolean) {
    if (x.sample)
      return <img alt="" src={photo(post ? x.sample + 12 : x.sample)} />;
    if (x.has_photo)
      return (
        <img
          alt=""
          src={"/api/" + (post ? "posts" : "listings") + "/" + x.id + "/photo"}
        />
      );
    return (
      <div className="placeholder">
        <Camera />
      </div>
    );
  }
  function itemDetail(x: Item) {
    const post = name === "post",
      done = post ? x.resolved : x.sold;
    const path = (post ? "posts" : "listings") + "/" + x.id + "/";
    return (
      <div className="stack">
        <div className="detailImg">{itemPhoto(x, post)}</div>
        <b>
          {done
            ? t(post ? "Returned" : "Sold")
            : post
              ? t(x.kind)
              : x.price_fen
                ? money(x.price_fen)
                : t("Free")}{" "}
          · {t(x.category)}
          {!post && " · " + t(x.condition)}
        </b>
        {!x.mine && !done && (
          <div className="post-contact">
            {x.name && (
              <span className="line">
                <UserRound />
                <bdi>{x.name}</bdi>
                {!!x.verified && <StudentBadge label={t("Verified student")} />}
              </span>
            )}
            <button
              className="primary"
              disabled={busy}
              onClick={() =>
                x.sample
                  ? open("preview", x.id, x)
                  : auth(() => contact(name, x.id))
              }
            >
              <MessageCircle />
              {t("Send a message")}
            </button>
          </div>
        )}
        <p className="line">
          <MapPin />
          {post ? t(x.location) + " · " : ""}
          {t(x.campus)}
        </p>
        {post && (
          <p className="line">
            <CalendarDays />
            {x.event_date}
          </p>
        )}
        {!!x.description && (!x.sample || lang === "en") && (
          <p dir="auto">{x.description}</p>
        )}
        {user &&
          !x.mine &&
          !x.sample &&
          reportButton(post ? "post" : "listing", x.id)}
        {x.sample ? (
          <small>{t("Fictional example for the class demo.")}</small>
        ) : (
          <>
            {!post && user && (
              <button
                className="outline"
                onClick={() => openReviews("listing", x.id)}
              >
                <Star />
                {t("Seller reviews")}
              </button>
            )}
            {staff && (
              <button
                className="outline"
                onClick={() =>
                  openModeration({
                    kind: post ? "post" : "listing",
                    id: x.id,
                    label: x.title,
                  })
                }
              >
                <ShieldCheck />
                {t("Moderate post")}
              </button>
            )}
            {post && !done && x.contact && (
              <div className="box">
                <b>{t("Contact or pickup instructions")}</b>
                <p dir="auto">{x.contact}</p>
              </div>
            )}
            {x.mine && (
              <>
                <button
                  className="primary"
                  onClick={() =>
                    run(() =>
                      action(
                        path + (done ? "reopen" : post ? "resolve" : "sold"),
                      ),
                    )
                  }
                >
                  {t(
                    done
                      ? "Reopen"
                      : post
                        ? "Mark as returned"
                        : "Mark as sold",
                  )}
                </button>
                <div className="row">
                  <button
                    className="outline"
                    onClick={() => open(post ? "report" : "sell", x.id, x)}
                  >
                    {t("Edit")}
                  </button>
                  <button
                    className="danger"
                    onClick={() =>
                      confirm(t("Are you sure?")) &&
                      run(() => action(path + "delete"))
                    }
                  >
                    <Trash2 />
                    {t("Delete")}
                  </button>
                </div>
              </>
            )}
          </>
        )}
      </div>
    );
  }
  function roomPanel() {
    const preview = name === "preview";
    const subject = preview ? modal.item : currentRoom;
    const teamGame =
      currentRoom?.kind === "team"
        ? games.find((game) => game.id === currentRoom.target)
        : undefined;
    const report = preview ? modal.item?.kind : currentRoom?.report_kind;
    const price = subject?.price_fen;
    const itemChat =
      preview ||
      currentRoom?.kind === "post" ||
      currentRoom?.kind === "listing";
    const suggestion = report
      ? report === "Lost"
        ? "I may have found this."
        : "I think this is mine."
      : price
        ? "Is the price negotiable?"
        : "Is this still available?";
    return (
      <>
        <button
          className="plain"
          onClick={() =>
            preview
              ? open(report ? "post" : "listing", modal.id, modal.item)
              : open("Messages")
          }
        >
          <ArrowLeft />
          {t(preview ? "Back to post" : "Messages")}
        </button>
        {itemChat && subject && (
          <div className="chat-item">
            <b>{preview ? t(subject.title) : subject.title}</b>
            {report ? (
              <span>{t(subject.resolved ? "Returned" : report)}</span>
            ) : price != null ? (
              <bdi>
                {subject.sold ? t("Sold") : price ? money(price) : t("Free")}
              </bdi>
            ) : null}
          </div>
        )}
        {!preview &&
          currentRoom?.kind === "listing" &&
          currentRoom.sold &&
          price != null && (
            <button
              className="outline"
              onClick={() => openReviews("listing", currentRoom.target)}
            >
              <Star />
              {t(currentRoom.initiator ? "Rate seller" : "Seller reviews")}
            </button>
          )}
        {!preview &&
          teamGame?.joined &&
          !teamGame.cancelled &&
          teamGame.finish <= now() && (
            <button
              className="outline"
              onClick={() => openReviews("game", teamGame.id)}
            >
              <Star />
              {t("Rate host")}
            </button>
          )}
        {preview && (
          <small className="demo-note">
            {t(
              "This is a sample post. Messages here stay in this preview and disappear when you close it.",
            )}
          </small>
        )}
        <div className="history" role="log">
          {!messages.length && <small>{t("No messages yet")}</small>}
          {messages.map((m) => (
            <div className={m.mine ? "bubble own" : "bubble"} key={m.id}>
              <small>
                {m.name}
                {!!m.verified && (
                  <StudentBadge label={t("Verified student")} />
                )}{" "}
                · {clock(m.created)}
              </small>
              <p dir="auto">{m.body}</p>
            </div>
          ))}
        </div>
        {itemChat &&
          !messages.length &&
          (preview || currentRoom?.initiator) &&
          !subject?.sold &&
          !subject?.resolved && (
            <button
              className="soft suggestion"
              onClick={() => {
                if (composer.current) {
                  composer.current.value = t(suggestion);
                  if (composer.current.form)
                    submissionIds.current.delete(composer.current.form);
                  composer.current.focus();
                  composer.current.select();
                }
              }}
            >
              {t(suggestion)}
            </button>
          )}
        <form
          className="row"
          onChange={(e) => submissionIds.current.delete(e.currentTarget)}
          onSubmit={(e) => {
            e.preventDefault();
            const target = e.currentTarget,
              data = new FormData(target);
            const body = String(data.get("body") || "").trim();
            if (!body) return;
            if (preview) {
              setMessages((previous) => [
                ...previous,
                {
                  id: previous.length + 1,
                  name: t("You"),
                  mine: true,
                  body,
                  created: now(),
                },
              ]);
              target.reset();
              return;
            }
            run(async () => {
              const path = "rooms/" + modal.id;
              const r =
                (await submitContent<{ messages: Message[] }>(
                  path,
                  data,
                  target,
                )) ?? (await api<{ messages: Message[] }>(path));
              if (target.isConnected) {
                submissionIds.current.delete(target);
                target.reset();
                setMessages(r.messages);
              }
              await refresh();
            });
          }}
        >
          <input
            ref={composer}
            readOnly={busy}
            placeholder={t("Write a message")}
            aria-label={t("Write a message")}
            name="body"
            dir="auto"
            maxLength={1500}
            required
          />
          <button aria-label={t("Send")} className="primary" disabled={busy}>
            <Send />
          </button>
        </form>
      </>
    );
  }
  function reviewAccount(member: Member, act: string) {
    return form(
      act,
      <>
        <strong>
          {member.name} · <bdi>{member.username}</bdi>
        </strong>
        {["Ban", "Unban"].includes(act) ? (
          input("reason", "Reason", "text", "", { maxLength: 160 })
        ) : (
          <p>
            {t(
              act === "Verify account"
                ? "Confirm student identity to grant Study Mode access."
                : "Admins can ban and unban students.",
            )}
          </p>
        )}
        <button
          className="outline"
          type="button"
          onClick={() => {
            setReview(null);
            setError("");
          }}
        >
          {t("Cancel")}
        </button>
      </>,
      async (data) => {
        data.set("username", member.username);
        data.set("action", act);
        await api("admin/action", data);
        reloadDirectory();
        setReview(null);
        setError("");
        say("Done");
      },
    );
  }
  function supportRequests(tickets: Directory["tickets"]) {
    if (!tickets.length)
      return <p className="admin-empty">{t("No open requests")}</p>;
    return (
      <div className="admin-panel">
        {tickets.map((x) => {
          const handle = async (act: string, data = new FormData()) => {
            data.set("ticket", String(x.id));
            data.set("action", act);
            const res = await api<{ id?: number }>("admin/support", data);
            if (res.id) {
              await refresh();
              open("room", res.id);
              return;
            }
            reloadDirectory();
            setError("");
            say("Done");
          };
          return (
            <div className="ticket stack" key={x.id}>
              <b>
                #{x.id} · <bdi>{x.student}</bdi> {x.holder && " · " + x.holder}
              </b>
              <p>{x.detail}</p>
              <small>
                {t("Contact")} · <bdi>{x.contact}</bdi>
              </small>
              {x.holder && (
                <>
                  <button
                    className="outline"
                    disabled={busy}
                    onClick={() => run(() => handle("Contact holder"))}
                  >
                    {t("Contact holder")}
                  </button>
                  {form(
                    "Correct ID",
                    <>
                      {input(
                        "new",
                        "Correct ID for the current holder",
                        "text",
                        "",
                        {
                          pattern: "[A-Za-z0-9]{4,24}",
                          dir: "ltr",
                          maxLength: 24,
                        },
                      )}
                      <label className="row">
                        <input
                          type="checkbox"
                          required
                          name="verified"
                          value="yes"
                        />
                        {t("I verified both identities and the new ID.")}
                      </label>
                    </>,
                    (data) => handle("Correct ID", data),
                  )}
                </>
              )}
              <button
                className="plain"
                disabled={busy}
                onClick={() => {
                  if (confirm(t("Are you sure?")))
                    run(() => handle("Close request"));
                }}
              >
                {t("Close request")}
              </button>
            </div>
          );
        })}
      </div>
    );
  }
  function recentChanges(history: Directory["history"]) {
    if (!history.length)
      return <p className="admin-empty">{t("No recent changes")}</p>;
    return (
      <div className="admin-panel">
        {history.map((h, i) => (
          <div className="ticket" key={i}>
            <bdi>{h.actor}</bdi> · {t(h.action)}
            {h.actor !== h.target && (
              <>
                {" "}
                · <bdi>{h.target}</bdi>
              </>
            )}
            <br />
            <small>
              {date(h.created)} {clock(h.created)}{" "}
              {h.reason && " · " + h.reason}
            </small>
          </div>
        ))}
      </div>
    );
  }
  function accountTable({ users, page: current, pages, total }: Directory) {
    if (!users.length) return <p className="admin-empty">{t("No results")}</p>;
    const firstPage = Math.max(1, Math.min(current - 2, pages - 4));
    const pageNumbers = Array.from(
      { length: Math.min(5, pages) },
      (_, i) => firstPage + i,
    );
    return (
      <>
        <div
          className="admin-table-scroll"
          tabIndex={0}
          aria-label={t("Accounts")}
        >
          <table className="admin-table">
            <thead>
              <tr>
                {[
                  "Display name",
                  "Student ID",
                  "Campus",
                  "Role",
                  "Actions",
                ].map((label) => (
                  <th
                    key={label}
                    scope="col"
                    className={
                      label === "Student ID"
                        ? "admin-id"
                        : label === "Campus"
                          ? "admin-campus"
                          : undefined
                    }
                  >
                    {t(label)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {users.map((member) => {
                const actions: string[] = [];
                if (
                  !member.verified &&
                  !member.banned &&
                  (member.role === "Student" ||
                    (user?.role === "Founder" && member.role === "Admin"))
                )
                  actions.push("Verify account");
                if (member.role === "Student")
                  actions.push(member.banned ? "Unban" : "Ban");
                if (
                  user?.role === "Founder" &&
                  member.role !== "Founder" &&
                  !member.banned
                )
                  actions.unshift(
                    member.role === "Admin" ? "Remove admin" : "Make admin",
                  );
                return (
                  <tr key={member.username}>
                    <th scope="row">
                      <bdi>{member.name}</bdi>
                      {!!member.verified && (
                        <StudentBadge label={t("Verified student")} />
                      )}
                      <small className="admin-compact">
                        <bdi>{member.username}</bdi> · {t(member.campus)}
                      </small>
                    </th>
                    <td className="admin-id">
                      <bdi>{member.username}</bdi>
                    </td>
                    <td className="admin-campus">{t(member.campus)}</td>
                    <td>
                      <span
                        className={
                          member.banned ? "admin-role blocked" : "admin-role"
                        }
                      >
                        {t(member.banned ? "Banned" : member.role)}
                      </span>
                    </td>
                    <td>
                      <div className="admin-actions">
                        {actions.map((act) => (
                          <button
                            key={act}
                            className={act === "Ban" ? "blockUser" : ""}
                            disabled={busy}
                            onClick={() => {
                              setError("");
                              setReview({ member, act });
                              window.scrollTo(0, 0);
                            }}
                          >
                            {t(act)}
                          </button>
                        ))}
                        {member.username !== user?.student &&
                          !member.banned &&
                          (member.role === "Student" ||
                            (member.role === "Admin" &&
                              user?.role === "Founder")) && (
                            <button
                              disabled={busy}
                              onClick={() =>
                                openModeration({
                                  username: member.username,
                                  label: member.name,
                                  publishingUntil: member.publishing_until,
                                })
                              }
                            >
                              {t(
                                member.publishing_until
                                  ? "Manage publishing pause"
                                  : "Pause publishing",
                              )}
                            </button>
                          )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="admin-pagination">
          <p role="status">
            {t("Accounts")} · {total.toLocaleString(lang)}
            {" · "}
            {t("Page")}{" "}
            <bdi>
              {current}/{pages}
            </bdi>
          </p>
          {pages > 1 && (
            <div
              role="group"
              className="admin-page-buttons"
              aria-label={t("Pages")}
            >
              <button
                className="outline"
                disabled={busy || current === 1}
                onClick={() => changeAdminPage(current - 1)}
              >
                {t("Previous")}
              </button>
              {pageNumbers.map((number) => (
                <button
                  key={number}
                  className={number === current ? "primary" : "outline"}
                  aria-current={number === current ? "page" : undefined}
                  aria-label={t("Page") + " " + number}
                  disabled={busy}
                  onClick={() => number !== current && changeAdminPage(number)}
                >
                  {number}
                </button>
              ))}
              <button
                className="outline"
                disabled={busy || current === pages}
                onClick={() => changeAdminPage(current + 1)}
              >
                {t("Next")}
              </button>
            </div>
          )}
        </div>
      </>
    );
  }
  function manage() {
    return (
      <section className="admin-page" aria-labelledby="admin-heading">
        <div className="admin-heading">
          <div>
            <h1 id="admin-heading">{t("Admin dashboard")}</h1>
            <p>{t("Only accounts on this device are affected.")}</p>
          </div>
          <span className="admin-role">
            <ShieldCheck />
            {t(user!.role)}
          </span>
        </div>
        <div
          className="tabs admin-tabs"
          role="group"
          aria-label={t("Admin dashboard")}
        >
          {adminTabs.map((view) => (
            <button
              key={view}
              aria-pressed={adminTab === view}
              disabled={busy}
              onClick={() => {
                setReview(null);
                setError("");
                setAdminTab(view);
              }}
            >
              {t(view)}
              {view === "ID requests" && !!directory?.tickets.length && (
                <span>{directory.tickets.length}</span>
              )}
              {view === "Student verification" &&
                !!directory?.verifications.length && (
                  <span>{directory.verifications.length}</span>
                )}
            </button>
          ))}
        </div>
        {adminTab === "Accounts" && (
          <label className="admin-search">
            <Search aria-hidden="true" />
            <input
              type="search"
              placeholder={t("Name or student ID")}
              aria-label={t("Name or student ID")}
              value={term}
              maxLength={64}
              disabled={busy}
              onChange={(e) => {
                setTerm(e.target.value);
                setDirectory(null);
                setDirectoryError("");
                setReview(null);
                setError("");
                setAdminPage(1);
              }}
            />
          </label>
        )}
        {review && (
          <div className="admin-panel admin-review">
            <h2>{t(review.act)}</h2>
            {reviewAccount(review.member, review.act)}
          </div>
        )}
        {error && !name && (
          <p className="error" role="alert">
            {t(error)}
          </p>
        )}
        {directoryError ? (
          <div className="admin-empty">
            <p role="alert">{t(directoryError)}</p>
            <button className="outline" onClick={reloadDirectory}>
              {t("Refresh the dashboard")}
            </button>
          </div>
        ) : directory ? (
          adminTab === "Accounts" ? (
            accountTable(directory)
          ) : adminTab === "ID requests" ? (
            supportRequests(directory.tickets)
          ) : adminTab === "Student verification" ? (
            <VerificationQueue
              tickets={directory.verifications}
              busy={busy}
              t={t}
              decide={(id, decision) =>
                run(async () => {
                  await api("admin/verifications/" + id, { decision });
                  reloadDirectory();
                  say("Done");
                })
              }
            />
          ) : adminTab === "Reported posts" ? (
            <Reports
              api={api}
              t={t}
              lang={lang}
              moderate={openModeration}
              focus={reportFocus}
            />
          ) : (
            recentChanges(directory.history)
          )
        ) : (
          <p className="admin-empty" role="status">
            {t("Loading")}
          </p>
        )}
      </section>
    );
  }
  function dialogBody() {
    if (name === "Report post" && reportTarget)
      return (
        <ReportForm
          t={t}
          busy={busy}
          submit={(data) =>
            run(async () => {
              await api(
                "reports/" + reportTarget.kind + "/" + reportTarget.id,
                data,
              );
              close();
              say("Report sent");
            })
          }
        />
      );
    if (name === "Moderate post or account" && staff && moderationTarget) {
      const target = moderationTarget;
      return (
        <ContentModeration
          target={target}
          busy={busy}
          t={t}
          submit={(data) =>
            run(async () => {
              if ("kind" in target) {
                await api(
                  "admin/content/" + target.kind + "/" + target.id,
                  data,
                );
              } else {
                data.set("username", target.username);
                await api("admin/publishing", data);
              }
              close();
              setSocialRevision((version) => version + 1);
              if (adminOpen) reloadDirectory();
              await refresh();
              if (lost && !socialOpen && !adminOpen) await fetchPosts();
              say("Done");
            })
          }
        />
      );
    }
    if (name === "Verify student ID" && user) return studentVerification();
    if ((name === "Host reviews" || name === "Seller reviews") && modal.id) {
      return (
        <StudentReviews
          key={hub.visibility_revision}
          kind={name === "Host reviews" ? "game" : "listing"}
          id={modal.id}
          lang={lang}
          t={t}
          api={api}
          back={() => {
            const previous = reviewBack.current;
            open(previous.name, previous.id, previous.item);
          }}
        />
      );
    }
    if (name === "Contact support")
      return form(
        "Send request",
        <>
          <small>
            {t(
              "ID already taken? Staff on this device can review your request. Never send passwords or ID photos.",
            )}
          </small>
          {input("student", "Student ID", "text", user?.student || "", {
            maxLength: 24,
            pattern: "[A-Za-z0-9]{4,24}",
            dir: "ltr",
          })}
          {input("contact", "Email or WeChat", "text", "", { maxLength: 100 })}
          <label>
            {t("What happened?")}
            <textarea required name="detail" maxLength={400} rows={4} />
          </label>
        </>,
        async (data) => {
          await api("support", data);
          open("Request sent");
        },
      );
    if (name === "Request sent")
      return (
        <p>{t("Staff can now contact you using the details you provided.")}</p>
      );
    if (name === "Change password")
      return form(
        "Change password",
        <>
          {input("current", "App password", "password", "", {
            autoComplete: "current-password",
            maxLength: 128,
          })}
          {input("new", "New password", "password", "", {
            minLength: 8,
            maxLength: 128,
            autoComplete: "new-password",
          })}
        </>,
        (data) => action("password", data),
      );
    if (["Sign in", "Register", "Profile"].includes(name)) return account();
    if (name === "Host a game" || name === "Find a match") return gameForm();
    if (name === "game" && selected) return gameDetail(selected);
    if (name === "preview" || (name === "room" && currentRoom))
      return roomPanel();
    if (name === "post" && modal.item) return itemDetail(modal.item);
    if (name === "listing") {
      const listing = listings.find((x) => x.id === modal.id);
      if (listing) return itemDetail(listing);
    }
    if (name === "report" || name === "sell") return itemForm();
    if (name === "Notifications")
      return alerts.length ? (
        alerts.map((a) =>
          a.kind === "notice" ? (
            <div className="entry" key={a.id}>
              <Bell />
              <span>{t(a.event)}</span>
            </div>
          ) : (
            <button
              key={a.id}
              className="entry"
              onClick={() => {
                if (a.kind === "flag") {
                  dashboard();
                  setReview(null);
                  setReportFocus(a.target);
                  setAdminTab("Reported posts");
                } else run(() => viewItem(a.kind as Kind, a.target));
              }}
            >
              <Bell />
              <span>
                {t(a.event)}
                <small>
                  {t(a.label)} · {date(a.created)} {clock(a.created)}
                </small>
              </span>
              <ChevronRight />
            </button>
          ),
        )
      ) : (
        <small>{t("No notifications yet")}</small>
      );
    if (name === "Messages")
      return rooms.some((r) => r.kind === "team" || r.latest) ? (
        rooms
          .filter((r) => r.kind === "team" || r.latest)
          .map((r) => (
            <button
              className="entry"
              key={r.id}
              onClick={() => open("room", r.id)}
            >
              <MessageCircle />
              <span>
                {r.name || t("Team chat")}
                {!!r.verified && (
                  <StudentBadge label={t("Verified student")} />
                )}{" "}
                · {t(r.title)}
                <small>{r.preview}</small>
              </span>
              {!!r.unread && <i />}
              <ChevronRight />
            </button>
          ))
      ) : (
        <small>{t("No messages yet")}</small>
      );
    return <small>{t("No longer available")}</small>;
  }
  const heading =
    name === "preview"
      ? "Chat preview"
      : name === "game"
        ? selected?.sport
        : name === "room"
          ? currentRoom?.name || currentRoom?.title
          : modal.item?.title ||
            (name === "report"
              ? "Report an item"
              : name === "sell"
                ? "Sell an item"
                : name);
  const visibleGames = games.filter(
    (g) =>
      (tab === "mine" ? g.mine || g.joined : !g.cancelled && g.start > now()) &&
      (!campus || campus === g.campus) &&
      (!filter ||
        (filter === "Other" ? !sports.includes(g.sport) : filter === g.sport)),
  );
  const visibleItems = lost
    ? posts
    : listings
        .filter(
          (x) =>
            (tab === "mine" ? x.mine : tab === "saved" ? x.saved : !x.sold) &&
            (!campus || x.campus === campus) &&
            (!filter || x.category === filter) &&
            [
              x.title,
              t(x.title),
              x.campus,
              t(x.campus),
              x.description,
              t(x.category),
            ]
              .join(" ")
              .toLowerCase()
              .includes(query.trim().toLowerCase()),
        )
        .sort((a, b) =>
          sort === "Lowest price"
            ? a.price_fen - b.price_fen
            : sort === "Highest price"
              ? b.price_fen - a.price_fen
              : sort === "Oldest first"
                ? a.created - b.created
                : b.created - a.created,
        );
  return (
    <>
      <header>
        <div className="wrap top">
          <div className="brand-group">
            <button
              className="brand"
              dir="ltr"
              onClick={() => navigate("game")}
            >
              <img src="/static/mark.svg" alt="" />
              ZJUT <span>APP</span>
            </button>
            <button
              className="mode-switch"
              title={t(studying ? "Campus Mode" : "Study Mode")}
              onClick={switchMode}
              aria-label={t(studying ? "Campus Mode" : "Study Mode")}
            >
              {studying ? <LayoutGrid /> : <GraduationCap />}
              <span>{t(studying ? "Campus Mode" : "Study Mode")}</span>
            </button>
          </div>
          {!studying && (
            <nav>
              {sections.map(([k, title, Icon]) => (
                <button
                  key={k}
                  aria-current={
                    !adminOpen && !socialOpen && page === k ? "page" : undefined
                  }
                  data-section={k}
                  onClick={() => navigate(k)}
                >
                  <Icon />
                  {t(title)}
                </button>
              ))}
              <button
                aria-current={socialOpen ? "page" : undefined}
                data-section="social"
                onClick={openSocial}
              >
                <UsersRound />
                {t("Social")}
              </button>
              {staff && (
                <button
                  aria-current={adminOpen ? "page" : undefined}
                  data-section="admin"
                  onClick={dashboard}
                >
                  <ShieldCheck />
                  {t("Admin dashboard")}
                </button>
              )}
            </nav>
          )}
          <div className="actions">
            {document.body.dataset.desktop === "true" && (
              <WindowControls t={t} onError={failure} />
            )}
            <label className="lang">
              <Globe2 />
              <span>{lang.split("-")[0].toUpperCase()}</span>
              <ChevronDown />
              <select
                aria-label="Language"
                value={lang}
                onChange={(e) => setLang(e.target.value)}
              >
                {languages.map((l, i) => (
                  <option key={l} value={l}>
                    {names[i]}
                  </option>
                ))}
              </select>
            </label>
            <button
              className="round"
              aria-label={t("Messages")}
              onClick={() => auth(() => open("Messages"))}
            >
              <MessageCircle />
              {hasUnread && <i />}
            </button>
            <button
              className="round"
              aria-label={t("Notifications")}
              onClick={() => auth(() => open("Notifications"))}
            >
              <Bell />
              {!!unread && <i />}
            </button>
            {user ? (
              <button
                className="avatar"
                aria-label={t("Profile")}
                onClick={() => open("Profile")}
              >
                {Array.from(user.name)[0].toUpperCase()}
              </button>
            ) : (
              <button
                className="primary login"
                onClick={() => {
                  pending.current = null;
                  open("Sign in");
                }}
              >
                {t("Sign in")}
              </button>
            )}
          </div>
        </div>
      </header>
      {document.body.dataset.classroom === "true" && (
        <div className="classroom-banner">
          <div className="wrap">
            <strong>{t("Classroom demo")}</strong>
            <span>{t("Separate accounts, games, and messages")}</span>
          </div>
        </div>
      )}
      {user?.publishing_pause && (
        <div className="publishing-banner wrap" role="status">
          <strong>{t("Publishing is paused")}</strong>
          <span>
            {t("Available again")}{" "}
            <bdi>
              {new Date(user.publishing_pause.until * 1000).toLocaleString(
                lang,
                {
                  dateStyle: "medium",
                  timeStyle: "short",
                  timeZone: "Asia/Shanghai",
                },
              )}
            </bdi>
            {" · "}
            {user.publishing_pause.reason}
          </span>
        </div>
      )}
      {studying && user ? (
        <StudyPage
          key={user.student}
          api={api}
          t={t}
          lang={lang}
          campus={user.campus}
          report={(id) => report("study", id)}
        />
      ) : socialOpen ? (
        <main className="wrap">
          <SocialPage
            key={user?.student || "guest"}
            signedIn={!!user}
            api={api}
            t={t}
            lang={lang}
            login={() => {
              pending.current = null;
              open("Sign in");
            }}
            message={async (handle) => {
              const result = await api<{ id: number }>(
                "social/users/" + encodeURIComponent(handle) + "/message",
                {},
              );
              await refresh();
              open("room", result.id);
            }}
            report={(id) => report("social", id)}
            moderate={
              staff
                ? (id) =>
                    openModeration({
                      kind: "social",
                      id,
                      label: t("Social post"),
                    })
                : undefined
            }
            revision={String(hub.visibility_revision) + ":" + socialRevision}
          />
        </main>
      ) : adminOpen && staff ? (
        <main className="wrap">{manage()}</main>
      ) : (
        <main className="wrap">
          <section className={page === "listing" ? "hero market" : "hero"}>
            {season === "Winter" && (
              <div className="snow" aria-hidden="true">
                {Array.from({ length: 12 }, (_, i) => (
                  <span
                    key={i}
                    style={{
                      left: ((i * 41) % 101) + "%",
                      top: ((i * 29) % 97) + "%",
                      animationDelay: -i * 0.67 + "s",
                      animationDuration: 6 + (i % 7) + "s",
                      width: 2 + (i % 5),
                    }}
                  />
                ))}
              </div>
            )}
            <div className="copy">
              <p className="uni">
                <MapPin />
                {t("Zhejiang University of Technology")}
              </p>
              <h1>
                {t(
                  game
                    ? "Play Together"
                    : lost
                      ? "Lost & Found"
                      : "Campus Marketplace",
                )}
                <SeasonIcon className="rays" aria-label={t(season)} />
              </h1>
              {game ? (
                <>
                  <p>{t("Find teammates and join games on campus.")}</p>
                  <div className="row">
                    <button
                      className="primary"
                      onClick={() => auth(() => open("Find a match"))}
                    >
                      <Shuffle />
                      {t("Find a match")}
                    </button>
                    <button
                      className="outline"
                      onClick={() => auth(() => open("Host a game"))}
                    >
                      <Plus />
                      {t("Host a game")}
                    </button>
                  </div>
                </>
              ) : (
                <div className="row search">
                  <Search />
                  <input
                    type="search"
                    aria-label={t("Search")}
                    placeholder={t("Search items or places")}
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                  />
                  <button
                    className="primary"
                    onClick={() => auth(() => open(lost ? "report" : "sell"))}
                  >
                    <Plus />
                    {t(lost ? "Report an item" : "Sell an item")}
                  </button>
                </div>
              )}
            </div>
            <figure className="hero-photo">
              <img
                src="/static/pingfeng-library.jpg"
                alt={t("Front of Pingfeng Library")}
              />
              <figcaption>{t("Pingfeng Library")}</figcaption>
            </figure>
          </section>
          {game &&
            requests.map((r) => (
              <div className="request" key={r.id}>
                <span>
                  <b>
                    {t("Looking for a game")} · {t(r.sport)}
                  </b>
                  <p className="line">
                    {schedule(r)} · {t(r.campus)}
                  </p>
                </span>
                <button
                  onClick={() =>
                    run(() => action("requests/" + r.id + "/stop"))
                  }
                >
                  {t("Stop matching")}
                </button>
              </div>
            ))}
          <div className="tools">
            <div className="tabs">
              {(game ? ["browse", "mine"] : ["browse", "saved", "mine"]).map(
                (k) => (
                  <button
                    key={k}
                    aria-pressed={tab === k}
                    onClick={() =>
                      k === "browse" ? setTab(k) : auth(() => setTab(k))
                    }
                  >
                    {t(
                      k === "browse"
                        ? game
                          ? "Upcoming games"
                          : "Browse"
                        : k === "saved"
                          ? "Saved"
                          : game
                            ? "My games"
                            : "My posts",
                    )}
                  </button>
                ),
              )}
            </div>
            <div className="filters">
              {lost && select("All items", ["Lost", "Found"], kind, setKind)}
              {select("All campuses", campuses, campus, setCampus)}
              {select(
                game ? "All sports" : "All categories",
                categories,
                filter,
                setFilter,
              )}
              {!game &&
                select(
                  "Newest first",
                  lost
                    ? ["Newest first", "Oldest first"]
                    : [
                        "Newest first",
                        "Oldest first",
                        "Lowest price",
                        "Highest price",
                      ],
                  sort,
                  setSort,
                  false,
                )}
            </div>
          </div>
          {game ? (
            <div className="grid games">
              {visibleGames.map((g) => (
                <article key={g.id}>
                  <div className="photo">
                    {gamePhoto(g)}
                    <span className={"badge " + (g.matched ? "match" : "")}>
                      {gameStatus(g)}
                    </span>
                  </div>
                  <div className="info">
                    <h2>
                      <button
                        className="cover"
                        onClick={() => open("game", g.id)}
                      >
                        {t(g.sport)}
                      </button>
                    </h2>
                    <p className="line">{schedule(g)}</p>
                    <p className="line">
                      <MapPin />
                      {t(g.location)} · {t(g.campus)}
                    </p>
                    {g.name && (
                      <p className="line">
                        <UserRound />
                        <bdi>{g.name}</bdi>
                        {!!g.verified && (
                          <StudentBadge label={t("Verified student")} />
                        )}
                      </p>
                    )}
                    <div className="bottom">
                      <span>
                        <UsersRound />
                        <bdi>
                          {g.occupied}/{g.capacity}
                        </bdi>{" "}
                        {t("Players")}
                      </span>
                      <button
                        className="soft"
                        onClick={() => open("game", g.id)}
                      >
                        {t(
                          g.matched && !g.joined && g.occupied < g.capacity
                            ? "Match found"
                            : "Details",
                        )}
                        <ChevronRight />
                      </button>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="grid items">
              {visibleItems.map((x) => (
                <article key={x.id}>
                  <div className="photo">
                    {itemPhoto(x, lost)}
                    <span
                      className={
                        "badge " + (lost && x.kind === "Lost" ? "red" : "")
                      }
                    >
                      {t(
                        lost
                          ? x.resolved
                            ? "Returned"
                            : x.kind
                          : x.sold
                            ? "Sold"
                            : x.condition,
                      )}
                    </span>
                  </div>
                  <button
                    className="round save"
                    aria-label={t("Save") + " " + t(x.title)}
                    aria-pressed={!!x.saved}
                    onClick={() =>
                      auth(() =>
                        run(() =>
                          action(
                            (lost ? "posts/" : "listings/") +
                              x.id +
                              (x.saved ? "/unsave" : "/save"),
                            {},
                            true,
                          ),
                        ),
                      )
                    }
                  >
                    <Bookmark />
                  </button>
                  <div className="info">
                    <h2>
                      <button
                        className="cover"
                        onClick={() => run(() => viewItem(page, x.id))}
                      >
                        {t(x.title)}
                      </button>
                    </h2>
                    {!lost && (
                      <strong dir="ltr">
                        {x.price_fen ? money(x.price_fen) : t("Free")}
                      </strong>
                    )}
                    <p className="line">
                      <MapPin />
                      {lost ? t(x.location) + " · " : ""}
                      {t(x.campus)}
                    </p>
                    {!lost && x.name && (
                      <p className="line">
                        <UserRound />
                        <bdi>{x.name}</bdi>
                        {!!x.verified && (
                          <StudentBadge label={t("Verified student")} />
                        )}
                      </p>
                    )}
                    {lost && (
                      <p className="line">
                        <Clock3 />
                        {date(x.created)} · {clock(x.created)}
                      </p>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
          {(game ? !visibleGames.length : !visibleItems.length) && (
            <div className="empty">
              <h2>{t("No results")}</h2>
              <button className="outline" onClick={reset}>
                {t("Clear")}
              </button>
            </div>
          )}
          {lost && more && (
            <button
              className="outline more"
              onClick={() => run(() => fetchPosts(true))}
            >
              {t("Show more")}
            </button>
          )}
        </main>
      )}
      <footer className="wrap">
        ZJUT APP · {t("Student project")} ·{" "}
        <a href="https://www.lib.zjut.edu.cn/2022/0622/c5733a187468/page.htm">
          {t("Library photo")}
        </a>{" "}
        · <a href="https://www.pexels.com/">Pexels</a>
      </footer>
      <dialog
        ref={dialog}
        aria-labelledby="heading"
        onCancel={close}
        onClick={(e) => {
          if (e.target === dialog.current) close();
        }}
      >
        <div className="pad" key={name + modal.id}>
          <div className="title">
            <h2 id="heading">{t(heading || "Details")}</h2>
            <button aria-label={t("Close")} className="round" onClick={close}>
              <X />
            </button>
          </div>
          {name && dialogBody()}
          {error && (
            <p className="error" role="alert">
              {t(error)}
            </p>
          )}
        </div>
      </dialog>
      {notice && (
        <div role="status" className="toast">
          {t(notice)}
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
