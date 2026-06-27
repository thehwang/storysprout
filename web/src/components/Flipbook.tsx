import { useEffect, useRef, useState } from "react";
import type { BookPage } from "../api";

type Props = {
  pages: BookPage[];
  title: string;
};

export function Flipbook({ pages, title }: Props) {
  const [index, setIndex] = useState(0);
  const [autoPlay, setAutoPlay] = useState(true);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const page = pages[index];
  const total = pages.length;

  useEffect(() => {
    setIndex(0);
  }, [pages]);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || !page?.audio_url) return;
    audio.src = page.audio_url;
    if (autoPlay) {
      void audio.play().catch(() => undefined);
    }
  }, [index, page?.audio_url, autoPlay]);

  const playAudio = () => {
    const audio = audioRef.current;
    if (audio) void audio.play().catch(() => undefined);
  };

  if (!page) {
    return <p className="muted">No pages yet — the story is still growing!</p>;
  }

  return (
    <div className="flipbook">
      <article className="book-page">
        <h2 className="book-title">{title}</h2>
        <div className="page-badge-wrap">
          <span className="page-badge">Page {page.page} of {total}</span>
        </div>
        {page.image_url ? (
          <img
            className="flipbook-image"
            src={page.image_url}
            alt={`Picture for page ${page.page}`}
          />
        ) : (
          <div className="flipbook-image" role="img" aria-label="Picture loading" />
        )}
        <p className="flipbook-text">{page.text}</p>
        {page.audio_url && (
          <>
            <audio ref={audioRef} preload="auto" />
            <button type="button" className="btn btn-listen" onClick={playAudio}>
              🔊 Listen to this page
            </button>
          </>
        )}
      </article>

      <div className="flipbook-controls">
        <button
          type="button"
          className="btn btn-secondary"
          disabled={index === 0}
          onClick={() => setIndex((i) => i - 1)}
          aria-label="Previous page"
        >
          ← Back
        </button>
        <span className="page-indicator" aria-live="polite">
          {index + 1} / {total}
        </span>
        <button
          type="button"
          className="btn btn-secondary"
          disabled={index >= total - 1}
          onClick={() => setIndex((i) => i + 1)}
          aria-label="Next page"
        >
          Next →
        </button>
      </div>

      <label className="auto-play-label">
        <input type="checkbox" checked={autoPlay} onChange={(e) => setAutoPlay(e.target.checked)} />
        Read aloud when I turn the page
      </label>
    </div>
  );
}
