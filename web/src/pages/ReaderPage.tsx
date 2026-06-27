import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchBook, type BookDetail } from "../api";
import { Flipbook } from "../components/Flipbook";
import { ProvenancePanel } from "../components/ProvenancePanel";

export function ReaderPage() {
  const { runId } = useParams<{ runId: string }>();
  const [detail, setDetail] = useState<BookDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!runId) return;
    void fetchBook(runId)
      .then(setDetail)
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load book"));
  }, [runId]);

  if (error) {
    return (
      <div className="card">
        <p className="error">{error}</p>
        <Link to="/">Go home</Link>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="loading-screen">
        <div className="spinner" aria-hidden>
          📖
        </div>
        <p>Opening your book…</p>
      </div>
    );
  }

  if (detail.status !== "complete" || !detail.book) {
    return (
      <div className="card">
        <p>Your book is still growing ({detail.status}).</p>
        <Link to={`/book/${runId}/grow`}>See how it&apos;s doing</Link>
      </div>
    );
  }

  const shareUrl = window.location.href;
  const provenance = detail.provenance;

  const copyLink = async () => {
    await navigator.clipboard.writeText(shareUrl);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div>
      <div className="reader-top">
        <div>
          <h1 style={{ margin: 0 }}>{detail.book.title}</h1>
          <p className="muted">A story that started with: &ldquo;{detail.book.seed}&rdquo;</p>
        </div>
        <Link className="btn btn-secondary" to="/">
          🌱 Grow another
        </Link>
      </div>

      <Flipbook pages={detail.book.pages} title={detail.book.title} />

      <div className="card share-box" style={{ marginTop: "1.5rem" }}>
        <h2 style={{ fontSize: "1.2rem", margin: "0 0 0.5rem" }}>Share with a friend 💌</h2>
        <p className="muted">Send this link so they can read your book too!</p>
        <code>{shareUrl}</code>
        <button type="button" className="btn btn-soft btn-block" onClick={() => void copyLink()}>
          {copied ? "Copied! ✓" : "Copy link"}
        </button>
      </div>

      {provenance && runId && (
        <div className="card provenance-panel">
          <ProvenancePanel provenance={provenance} book={detail.book} runId={runId} />
        </div>
      )}
    </div>
  );
}
