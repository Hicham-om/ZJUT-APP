import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  Heart,
  Flag,
  MessageCircle,
  Search,
  ShieldCheck,
  Trash2,
  UserRound,
} from "lucide-react";
import { StudentBadge } from "./verification";
import { PhotoPicker } from "./photo-picker";

type Person = { name: string; username: string; verified: number };
type Profile = Person & {
  demo: boolean;
  mine: boolean;
  student_id?: string;
  share_student_id?: boolean;
  followers: number;
  following: number;
  followed: boolean;
};
type Post = Person & {
  id: number;
  body: string;
  created: number;
  mine: boolean;
  demo: number;
  liked: boolean;
  likes: number;
  comments: number;
  has_photo: boolean;
};
type Comment = Person & { id: number; body: string; created: number };
type Page = { posts: Post[]; next: number | null };
type Translate = (label: string) => string;
type API = <T>(
  path: string,
  data?: Record<string, string> | FormData,
  requestId?: string,
) => Promise<T>;

function Identity({
  person,
  open,
  t,
}: {
  person: Person;
  open: () => void;
  t: Translate;
}) {
  const letter = Array.from(
    person.name.trim() || person.username,
  )[0].toUpperCase();
  return (
    <button type="button" className="social-person" onClick={open}>
      <span className="social-avatar" aria-hidden="true">
        {letter}
      </span>
      <span>
        <strong>
          <bdi>{person.name}</bdi>
          {!!person.verified && <StudentBadge label={t("Verified student")} />}
        </strong>
        <small>
          <bdi>@{person.username}</bdi>
        </small>
      </span>
    </button>
  );
}

async function sendOnce(api: API, path: string, data: FormData, id: string) {
  try {
    return await api(path, data, id);
  } catch (failure) {
    if (!(failure instanceof Error) || failure.message !== "Already submitted")
      throw failure;
  }
}

function SocialPost({
  post,
  api,
  t,
  lang,
  open,
  report,
  moderate,
  onChange,
  onDelete,
}: {
  post: Post;
  api: API;
  t: Translate;
  lang: string;
  open: (handle: string) => void;
  report: (id: number) => void;
  moderate?: (id: number) => void;
  onChange: (patch: Partial<Post>) => void;
  onDelete: () => void;
}) {
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const requestId = useRef("");
  const path = "social/posts/" + post.id;
  type Replies = { comments: Comment[]; count: number };

  async function run(task: () => Promise<unknown>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Try again");
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className="social-post">
      <div className="social-post-head">
        <Identity person={post} open={() => open(post.username)} t={t} />
        <div className="social-post-meta">
          {!!post.demo && (
            <small className="social-demo">{t("Demo post")}</small>
          )}
          <time dateTime={new Date(post.created * 1000).toISOString()}>
            {new Date(post.created * 1000).toLocaleDateString(lang, {
              dateStyle: "medium",
              timeZone: "Asia/Shanghai",
            })}
          </time>
        </div>
      </div>
      {post.body && (
        <p className="social-text" dir="auto">
          {post.body}
        </p>
      )}
      {!!post.has_photo && (
        <img
          className="social-photo"
          src={"/api/" + path + "/photo"}
          alt={t("Photo attached to post")}
          loading="lazy"
        />
      )}
      <div className="social-post-actions">
        <button
          aria-pressed={post.liked}
          aria-label={t("Like") + " · " + post.likes}
          disabled={busy}
          onClick={() =>
            run(async () => {
              const liked = !post.liked;
              const result = await api<{ likes: number }>(path + "/like", {
                enabled: liked ? "1" : "0",
              });
              onChange({ liked, likes: result.likes });
            })
          }
        >
          <Heart /> {post.likes.toLocaleString(lang)}
        </button>
        <button
          aria-expanded={commentsOpen}
          disabled={busy}
          onClick={() => {
            setCommentsOpen(!commentsOpen);
            if (!commentsOpen)
              run(async () => {
                const result = await api<Replies>(path + "/comments");
                setComments(result.comments);
                onChange({ comments: result.count });
              });
          }}
        >
          <MessageCircle /> {t("Comments")} {post.comments.toLocaleString(lang)}
        </button>
        {!post.mine && (
          <button onClick={() => report(post.id)}>
            <Flag />
            {t("Report post")}
          </button>
        )}
        {moderate && (
          <button onClick={() => moderate(post.id)}>
            <ShieldCheck />
            {t("Moderate post")}
          </button>
        )}
        {!!post.mine && (
          <button
            disabled={busy}
            onClick={() => {
              if (confirm(t("Are you sure?")))
                run(async () => {
                  await api(path + "/delete", {});
                  onDelete();
                });
            }}
          >
            <Trash2 />
            {t("Delete")}
          </button>
        )}
      </div>
      {error && (
        <p className="error" role="alert">
          {t(error)}
        </p>
      )}
      {commentsOpen && (
        <div className="social-comments">
          {comments === null ? (
            !error && <p>{t("Loading")}</p>
          ) : (
            <>
              {!comments.length && <small>{t("No comments yet")}</small>}
              {post.comments > comments.length && (
                <small>{t("Showing recent comments")}</small>
              )}
              {comments.map((comment) => (
                <div className="social-comment" key={comment.id}>
                  <Identity
                    person={comment}
                    open={() => open(comment.username)}
                    t={t}
                  />
                  <p className="social-text" dir="auto">
                    {comment.body}
                  </p>
                </div>
              ))}
              <form
                className="social-row"
                onChange={() => {
                  requestId.current = "";
                }}
                onSubmit={(event) => {
                  event.preventDefault();
                  const target = event.currentTarget;
                  const data = new FormData(target);
                  run(async () => {
                    requestId.current ||= crypto.randomUUID();
                    await sendOnce(
                      api,
                      path + "/comments",
                      data,
                      requestId.current,
                    );
                    const result = await api<Replies>(path + "/comments");
                    setComments(result.comments);
                    onChange({ comments: result.count });
                    target.reset();
                    requestId.current = "";
                  });
                }}
              >
                <input
                  name="body"
                  aria-label={t("Write a comment")}
                  placeholder={t("Write a comment")}
                  required
                  maxLength={400}
                  readOnly={busy}
                />
                <button className="primary" disabled={busy}>
                  {t("Send")}
                </button>
              </form>
            </>
          )}
        </div>
      )}
    </article>
  );
}

export function SocialPage({
  signedIn,
  api,
  t,
  lang,
  login,
  message,
  report,
  moderate,
  revision,
}: {
  signedIn: boolean;
  api: API;
  t: Translate;
  lang: string;
  login: () => void;
  message: (handle: string) => Promise<void>;
  report: (id: number) => void;
  moderate?: (id: number) => void;
  revision: string;
}) {
  const [account, setAccount] = useState<Profile | null>();
  const [person, setPerson] = useState<Profile | null>(null);
  const [handle, setHandle] = useState("");
  const [scope, setScope] = useState("all");
  const [page, setPage] = useState<Page | null>(null);
  const [reload, setReload] = useState(0);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Person[]>([]);
  const [searched, setSearched] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [feedError, setFeedError] = useState("");
  const [searchError, setSearchError] = useState("");
  const requestId = useRef("");
  const hasProfile = !!account;

  async function run(task: () => Promise<unknown>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Try again");
    } finally {
      setBusy(false);
    }
  }
  function open(username: string) {
    setError("");
    setHandle(username);
  }
  function feedPath(before?: number) {
    const args = new URLSearchParams(
      handle ? { scope: "profile", username: handle } : { scope },
    );
    if (before) args.set("before", String(before));
    return "social/feed?" + args;
  }

  useEffect(() => {
    if (!signedIn) return;
    let active = true;
    api<{ profile: Profile | null }>("social/profile")
      .then(({ profile }) => {
        if (active) setAccount(profile);
      })
      .catch((failure) => {
        if (active) setError(failure.message);
      });
    return () => {
      active = false;
    };
  }, [api, signedIn]);

  useEffect(() => {
    if (!signedIn || !hasProfile) return;
    let active = true;
    setPage(null);
    setPerson(null);
    setFeedError("");
    Promise.all([
      api<Page>(feedPath()),
      handle
        ? api<{ profile: Profile }>(
            "social/users/" + encodeURIComponent(handle),
          )
        : null,
    ])
      .then(([nextPage, nextPerson]) => {
        if (!active) return;
        setPage(nextPage);
        setPerson(nextPerson?.profile ?? null);
      })
      .catch((failure) => {
        if (active) setFeedError(failure.message);
      });
    return () => {
      active = false;
    };
  }, [api, signedIn, hasProfile, handle, scope, reload, revision]);

  useEffect(() => {
    if (!signedIn || !hasProfile || !query.trim()) return;
    let active = true;
    const timer = window.setTimeout(() => {
      api<{ users: Person[] }>(
        "social/users?" + new URLSearchParams({ q: query }),
      )
        .then(({ users }) => {
          if (active) {
            setResults(users);
            setSearched(query);
          }
        })
        .catch((failure) => {
          if (active) setSearchError(failure.message);
        });
    }, 180);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [api, signedIn, hasProfile, query, revision]);

  return (
    <section className="social-page" aria-labelledby="social-heading">
      <header className="social-heading">
        <h1 id="social-heading">{t("Social")}</h1>
        {account && (
          <Identity
            person={account}
            open={() => open(account.username)}
            t={t}
          />
        )}
      </header>
      {error && (
        <p className="error" role="alert">
          {t(error)}
        </p>
      )}
      {!signedIn ? (
        <div className="social-setup stack">
          <p>{t("Sign in to join the campus feed.")}</p>
          <button className="primary" onClick={login}>
            {t("Sign in")}
          </button>
        </div>
      ) : account === undefined ? (
        !error && <p role="status">{t("Loading")}</p>
      ) : !account ? (
        <div className="social-setup stack">
          <h2>{t("Create a social account")}</h2>
          <p>{t("Choose a username for your student profile.")}</p>
          <form
            className="stack"
            onSubmit={(event) => {
              event.preventDefault();
              const data = new FormData(event.currentTarget);
              run(async () =>
                setAccount(
                  (await api<{ profile: Profile }>("social/profile", data))
                    .profile,
                ),
              );
            }}
          >
            <label>
              {t("Username")}
              <input
                name="username"
                required
                dir="ltr"
                minLength={3}
                maxLength={24}
                pattern="[A-Za-z0-9_]{3,24}"
                autoComplete="off"
              />
            </label>
            <small>{t("Use 3–24 letters, digits or underscores")}</small>
            <button className="primary" disabled={busy}>
              {t("Create a social account")}
            </button>
          </form>
        </div>
      ) : (
        <div className="social-layout">
          <aside className="social-discovery">
            <h2>{t("Find students")}</h2>
            <label className="social-search">
              <Search aria-hidden="true" />
              <input
                type="search"
                aria-label={t("Search by username")}
                placeholder={t("Search by username")}
                value={query}
                maxLength={25}
                onChange={(event) => {
                  setQuery(event.target.value);
                  setSearchError("");
                  setSearched("");
                }}
              />
            </label>
            {searchError && (
              <p className="error" role="alert">
                {t(searchError)}
              </p>
            )}
            {!!query.trim() &&
              searched === query &&
              (results.length ? (
                <div className="social-result-list">
                  {results.map((result) => (
                    <Identity
                      key={result.username}
                      person={result}
                      t={t}
                      open={() => open(result.username)}
                    />
                  ))}
                </div>
              ) : (
                <small>{t("No students found")}</small>
              ))}
            <div
              className="social-navigation"
              role="group"
              aria-label={t("Feed")}
            >
              <button
                aria-pressed={!handle && scope === "all"}
                disabled={busy}
                onClick={() => {
                  setHandle("");
                  setScope("all");
                }}
              >
                {t("Campus feed")}
              </button>
              <button
                aria-pressed={!handle && scope === "following"}
                disabled={busy}
                onClick={() => {
                  setHandle("");
                  setScope("following");
                }}
              >
                {t("Following")}
              </button>
            </div>
          </aside>
          <div className="social-stream">
            {handle && (
              <button
                className="plain social-back"
                onClick={() => setHandle("")}
              >
                <ArrowLeft />
                {t("Back to feed")}
              </button>
            )}
            {person && (
              <div className="social-setup stack">
                <div className="social-profile-head">
                  <Identity
                    person={person}
                    t={t}
                    open={() => open(person.username)}
                  />
                  {!person.mine && (
                    <div className="social-row">
                      <button
                        className={person.followed ? "outline" : "primary"}
                        disabled={busy}
                        onClick={() =>
                          run(async () => {
                            const result = await api<{ profile: Profile }>(
                              "social/users/" +
                                encodeURIComponent(person.username) +
                                "/follow",
                              { enabled: person.followed ? "0" : "1" },
                            );
                            setPerson(result.profile);
                          })
                        }
                      >
                        {t(person.followed ? "Unfollow" : "Follow")}
                      </button>
                      {person.demo ? (
                        <small className="social-demo">
                          {t("Demo profile")}
                        </small>
                      ) : (
                        <button
                          className="outline"
                          disabled={busy}
                          onClick={() => run(() => message(person.username))}
                        >
                          <MessageCircle />
                          {t("Send a message")}
                        </button>
                      )}
                    </div>
                  )}
                </div>
                {person.student_id && (
                  <p>
                    {t("Student ID")} · <bdi>{person.student_id}</bdi>
                  </p>
                )}
                <div className="social-row">
                  <span>
                    {person.followers.toLocaleString(lang)} {t("Followers")}
                  </span>
                  <span>
                    {person.following.toLocaleString(lang)} {t("Following")}
                  </span>
                </div>
                {person.mine && (
                  <label className="social-row social-privacy">
                    <input
                      type="checkbox"
                      checked={person.share_student_id ?? false}
                      disabled={busy}
                      onChange={(event) => {
                        const enabled = event.target.checked;
                        run(async () => {
                          const result = await api<{ profile: Profile }>(
                            "social/privacy",
                            { enabled: enabled ? "1" : "0" },
                          );
                          setPerson(result.profile);
                          setAccount(result.profile);
                        });
                      }}
                    />
                    {t("Show my student ID to other social accounts")}
                  </label>
                )}
              </div>
            )}
            {!handle && (
              <form
                className="social-composer stack"
                onChange={() => {
                  requestId.current = "";
                }}
                onSubmit={(event) => {
                  event.preventDefault();
                  const target = event.currentTarget;
                  const data = new FormData(target);
                  run(async () => {
                    requestId.current ||= crypto.randomUUID();
                    await sendOnce(
                      api,
                      "social/posts",
                      data,
                      requestId.current,
                    );
                    target.reset();
                    requestId.current = "";
                    setReload((version) => version + 1);
                  });
                }}
              >
                <label>
                  {t("New post")}
                  <textarea
                    name="body"
                    dir="auto"
                    rows={3}
                    maxLength={600}
                    readOnly={busy}
                    placeholder={t("Share something with campus")}
                  />
                </label>
                <div className="social-compose-footer">
                  <PhotoPicker label="Photo (optional)" t={t} disabled={busy} />
                  <button className="primary" disabled={busy}>
                    {t("Publish")}
                  </button>
                </div>
              </form>
            )}
            {feedError ? (
              <p className="error" role="alert">
                {t(feedError)}
              </p>
            ) : page ? (
              <>
                {page.posts.map((post) => (
                  <SocialPost
                    key={post.id}
                    post={post}
                    api={api}
                    t={t}
                    lang={lang}
                    open={open}
                    report={report}
                    moderate={moderate}
                    onChange={(patch) =>
                      setPage(
                        (current) =>
                          current && {
                            ...current,
                            posts: current.posts.map((p) =>
                              p.id === post.id ? { ...p, ...patch } : p,
                            ),
                          },
                      )
                    }
                    onDelete={() =>
                      setPage(
                        (current) =>
                          current && {
                            ...current,
                            posts: current.posts.filter(
                              (p) => p.id !== post.id,
                            ),
                          },
                      )
                    }
                  />
                ))}
                {!page.posts.length && (
                  <p className="social-setup">{t("No social posts yet")}</p>
                )}
                {page.next && (
                  <button
                    className="outline"
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        const next = await api<Page>(feedPath(page.next!));
                        setPage(
                          (current) =>
                            current && {
                              posts: [...current.posts, ...next.posts],
                              next: next.next,
                            },
                        );
                      })
                    }
                  >
                    {t("Show more")}
                  </button>
                )}
              </>
            ) : (
              <p role="status">{t("Loading")}</p>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
