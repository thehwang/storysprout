export type StyleOption = { id: string; label: string };

export type BookPage = {
  page: number;
  text: string;
  illustration_prompt: string;
  image_url: string | null;
  audio_url: string | null;
};

export type Book = {
  seed: string;
  style: string;
  title: string;
  character_bible: string;
  art_style_notes: string;
  pages: BookPage[];
  manifest_uris: string[];
};

export type PipelineStage = {
  id: string;
  label: string;
  kid_label: string;
  provider: string;
  model: string;
};

export type BookProvenance = {
  orchestrator: string;
  storage: string | null;
  stages: PipelineStage[];
  manifest_uris: string[];
  book_url: string | null;
  image_seed: number | null;
  run_id: string | null;
  created_at: string | null;
};

export type BookSummary = {
  run_id: string;
  seed: string;
  style: string;
  title: string | null;
  status: "queued" | "running" | "complete" | "failed";
  created_at: string;
  error?: string | null;
};

export type BookDetail = {
  run_id: string;
  status: BookSummary["status"];
  title: string | null;
  error: string | null;
  stage: string | null;
  message: string | null;
  book: Book | null;
  created_at: string | null;
  book_url: string | null;
  provenance: BookProvenance | null;
};

export type GrowEvent = {
  stage: string;
  message: string;
  status?: string;
};

export async function fetchStyles(): Promise<StyleOption[]> {
  const res = await fetch("/api/styles");
  if (!res.ok) throw new Error("Failed to load styles");
  return res.json();
}

export async function fetchBooks(): Promise<BookSummary[]> {
  const res = await fetch("/api/books");
  if (!res.ok) throw new Error("Failed to load books");
  return res.json();
}

export async function createBook(body: {
  seed: string;
  style: string;
  pages: number;
  local: boolean;
}): Promise<{ run_id: string }> {
  const res = await fetch("/api/books", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? "Failed to create book");
  }
  return res.json();
}

export async function fetchBook(runId: string): Promise<BookDetail> {
  const res = await fetch(`/api/books/${runId}`);
  if (!res.ok) throw new Error("Book not found");
  return res.json();
}

export function subscribeGrowEvents(
  runId: string,
  onEvent: (event: GrowEvent) => void,
  onDone: () => void,
): () => void {
  const source = new EventSource(`/api/books/${runId}/events`);
  source.onmessage = (msg) => {
    const event = JSON.parse(msg.data) as GrowEvent;
    onEvent(event);
    if (
      event.status === "complete" ||
      event.status === "failed" ||
      event.stage === "done" ||
      event.stage === "error"
    ) {
      source.close();
      onDone();
    }
  };
  source.onerror = () => {
    source.close();
    onDone();
  };
  return () => source.close();
}

export const STYLE_EMOJI: Record<string, string> = {
  watercolor: "🎨",
  storybook: "📖",
  nightlight: "🌙",
};

export const STAGE_EMOJI: Record<string, string> = {
  plan: "✏️",
  planning: "✏️",
  art: "🖼️",
  voice: "🔊",
  store: "📦",
  done: "🌟",
  error: "😿",
};
