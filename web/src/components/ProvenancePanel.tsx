import { useState } from "react";
import type { Book, BookProvenance } from "../api";
import { STAGE_EMOJI } from "../api";

type Props = {
  provenance: BookProvenance;
  book: Book;
  runId: string;
};

export function ProvenancePanel({ provenance, book, runId }: Props) {
  const [grownUpOpen, setGrownUpOpen] = useState(false);
  const [pageDetailsOpen, setPageDetailsOpen] = useState(false);

  return (
    <section className="provenance-panel" aria-labelledby="provenance-title">
      <div className="provenance-header">
        <span className="provenance-badge" aria-hidden>
          🪄
        </span>
        <div>
          <h2 id="provenance-title">How this book was made</h2>
          <p className="provenance-lead">
            StorySprout grew this story in three friendly steps — just for you!
          </p>
        </div>
      </div>

      <ol className="provenance-steps">
        {provenance.stages.map((stage, i) => (
          <li key={stage.id} className="provenance-step">
            <span className="step-number">{i + 1}</span>
            <span className="step-icon" aria-hidden>
              {STAGE_EMOJI[stage.id] ?? "✨"}
            </span>
            <div>
              <strong>{stage.kid_label}</strong>
              <p className="step-detail">{stage.label}</p>
            </div>
          </li>
        ))}
      </ol>

      <p className="provenance-foot">
        All wrapped up with <strong>{provenance.orchestrator}</strong>
        {provenance.storage ? (
          <>
            {" "}
            and saved on <strong>{provenance.storage}</strong>
          </>
        ) : null}
        .
      </p>

      <button
        type="button"
        className="btn btn-soft btn-block"
        aria-expanded={grownUpOpen}
        onClick={() => setGrownUpOpen((v) => !v)}
      >
        {grownUpOpen ? "Hide grown-up details ▲" : "Grown-ups: see the tech magic ▼"}
      </button>

      {grownUpOpen && (
        <div className="provenance-tech card-inner">
          <dl className="tech-grid">
            <div>
              <dt>Run ID</dt>
              <dd>
                <code>{runId}</code>
              </dd>
            </div>
            {provenance.created_at && (
              <div>
                <dt>Created</dt>
                <dd>{new Date(provenance.created_at).toLocaleString()}</dd>
              </div>
            )}
            <div>
              <dt>Seed idea</dt>
              <dd>{book.seed}</dd>
            </div>
            <div>
              <dt>Art style</dt>
              <dd>{book.style}</dd>
            </div>
            {provenance.image_seed != null && (
              <div>
                <dt>Image seed</dt>
                <dd>{provenance.image_seed}</dd>
              </div>
            )}
          </dl>

          <h3>Pipeline (Genblaze → GMI Cloud)</h3>
          <ul className="tech-list">
            {provenance.stages.map((s) => (
              <li key={s.id}>
                <strong>{s.label}</strong> — {s.provider} / <code>{s.model}</code>
              </li>
            ))}
          </ul>

          <h3>Character bible</h3>
          <p className="tech-quote">{book.character_bible}</p>

          {provenance.book_url && (
            <p>
              <a href={provenance.book_url} target="_blank" rel="noreferrer">
                book.json on B2 ↗
              </a>
            </p>
          )}

          {provenance.manifest_uris.length > 0 && (
            <>
              <h3>Genblaze manifests</h3>
              <ul className="tech-list">
                {provenance.manifest_uris.map((uri) => (
                  <li key={uri}>
                    <a href={uri} target="_blank" rel="noreferrer">
                      {uri.length > 72 ? `${uri.slice(0, 69)}…` : uri}
                    </a>
                  </li>
                ))}
              </ul>
            </>
          )}

          <button
            type="button"
            className="btn btn-soft btn-block"
            aria-expanded={pageDetailsOpen}
            onClick={() => setPageDetailsOpen((v) => !v)}
          >
            {pageDetailsOpen ? "Hide illustration prompts ▲" : "Per-page illustration prompts ▼"}
          </button>

          {pageDetailsOpen && (
            <ul className="prompt-list">
              {book.pages.map((p) => (
                <li key={p.page}>
                  <strong>Page {p.page}</strong>
                  <p>{p.illustration_prompt}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
