import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  STYLE_EMOJI,
  createBook,
  fetchBooks,
  fetchStyles,
  type BookSummary,
  type StyleOption,
} from "../api";

export function HomePage() {
  const navigate = useNavigate();
  const [seed, setSeed] = useState("a shy dragon afraid of the dark");
  const [style, setStyle] = useState("watercolor");
  const [pages, setPages] = useState(5);
  const [styles, setStyles] = useState<StyleOption[]>([]);
  const [recent, setRecent] = useState<BookSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void fetchStyles().then(setStyles).catch(console.error);
    void fetchBooks().then(setRecent).catch(console.error);
  }, []);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const { run_id } = await createBook({ seed, style, pages, local: true });
      navigate(`/book/${run_id}/grow`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong — try again!");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="hero">
        <h1>Plant a story seed 🌱</h1>
        <p>
          Tell us one little idea — we&apos;ll grow a picture book with art and a friendly
          voice to read it to you!
        </p>
      </div>

      <form className="card" onSubmit={onSubmit}>
        <div className="field">
          <label htmlFor="seed">Your story idea</label>
          <textarea
            id="seed"
            value={seed}
            onChange={(e) => setSeed(e.target.value)}
            placeholder="e.g. a shy dragon who is afraid of the dark"
            required
            minLength={3}
          />
        </div>

        <div className="field">
          <label>Pick a look for your book</label>
          <div className="style-grid">
            {styles.map((s) => (
              <button
                key={s.id}
                type="button"
                className={`style-chip ${style === s.id ? "active" : ""}`}
                onClick={() => setStyle(s.id)}
              >
                <span className="chip-emoji">{STYLE_EMOJI[s.id] ?? "📚"}</span>
                {s.label}
              </button>
            ))}
          </div>
        </div>

        <div className="field">
          <label htmlFor="pages">How many pages?</label>
          <select id="pages" value={pages} onChange={(e) => setPages(Number(e.target.value))}>
            {[3, 4, 5, 6, 7, 8].map((n) => (
              <option key={n} value={n}>
                {n} pages
              </option>
            ))}
          </select>
        </div>

        {error && <p className="error">{error}</p>}

        <div className="form-actions">
          <button className="btn btn-primary" type="submit" disabled={loading}>
            {loading ? "Planting… 🌱" : "Grow my storybook! ✨"}
          </button>
        </div>
      </form>

      {recent.length > 0 && (
        <section>
          <h2 className="section-title">Books on the shelf</h2>
          <ul className="book-list card">
            {recent.map((b) => (
              <li key={b.run_id}>
                <Link to={b.status === "complete" ? `/book/${b.run_id}` : `/book/${b.run_id}/grow`}>
                  <span className="book-emoji" aria-hidden>
                    📕
                  </span>
                  <span>
                    {b.title ?? b.seed.slice(0, 48)}
                    {b.status !== "complete" && (
                      <span className="muted"> — still growing…</span>
                    )}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
