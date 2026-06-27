import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { STAGE_EMOJI, fetchBook, subscribeGrowEvents, type GrowEvent } from "../api";

const KID_MESSAGES: Record<string, string> = {
  planning: "Thinking up your story…",
  art: "Painting the pictures…",
  voice: "Recording the storyteller…",
  store: "Putting your book on the shelf…",
  done: "Your book is ready!",
  error: "Oh no — something went wrong.",
  queued: "Getting ready…",
  running: "Growing your book…",
};

export function GrowPage() {
  const { runId } = useParams<{ runId: string }>();
  const navigate = useNavigate();
  const [events, setEvents] = useState<GrowEvent[]>([]);
  const [status, setStatus] = useState<string>("running");
  const [title, setTitle] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!runId) return;

    const refresh = async () => {
      try {
        const detail = await fetchBook(runId);
        setStatus(detail.status);
        setTitle(detail.title);
        if (detail.error) setError(detail.error);
        if (detail.status === "complete") {
          navigate(`/book/${runId}`, { replace: true });
        }
      } catch {
        /* ignore during grow */
      }
    };

    void refresh();

    const unsub = subscribeGrowEvents(
      runId,
      (event) => {
        setEvents((prev) => {
          const key = `${event.stage}:${event.message}`;
          if (prev.some((e) => `${e.stage}:${e.message}` === key)) return prev;
          return [...prev, event];
        });
        if (event.status) setStatus(event.status);
      },
      () => void refresh(),
    );

    return unsub;
  }, [runId, navigate]);

  const latest = events[events.length - 1];
  const stageKey = latest?.stage ?? status;
  const kidMessage = KID_MESSAGES[stageKey] ?? "Working on your book…";

  return (
    <div>
      <div className="hero">
        <h1>Your book is growing! 🌿</h1>
        <p>This takes a few minutes — like watching a flower open.</p>
      </div>

      <div className="card progress-card">
        <div className="progress-mascot" aria-hidden>
          {STAGE_EMOJI[stageKey] ?? "🌱"}
        </div>
        <p style={{ fontFamily: "Baloo 2, system-ui", fontWeight: 800, fontSize: "1.25rem" }}>
          {kidMessage}
        </p>
        {title && <p className="muted">Title: {title}</p>}
        {latest && (
          <p className="muted" style={{ fontSize: "0.9rem" }}>
            {latest.message}
          </p>
        )}
        {error && <p className="error">{error}</p>}

        {events.length > 1 && (
          <ul className="progress-list">
            {events.map((ev, i) => (
              <li key={`${ev.stage}-${i}`}>
                <span className="progress-stage">{STAGE_EMOJI[ev.stage] ?? "✨"} {ev.stage}</span>
                {" — "}
                {ev.message}
              </li>
            ))}
          </ul>
        )}

        {status === "complete" && runId && (
          <Link className="btn btn-primary" to={`/book/${runId}`} style={{ display: "inline-block", marginTop: "1rem" }}>
            Open my book! 📖
          </Link>
        )}
      </div>
    </div>
  );
}
