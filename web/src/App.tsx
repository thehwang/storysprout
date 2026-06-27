import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { GrowPage } from "./pages/GrowPage";
import { HomePage } from "./pages/HomePage";
import { ReaderPage } from "./pages/ReaderPage";

export function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <header className="app-header">
          <Link className="logo" to="/">
            <span className="logo-icon" aria-hidden>
              🌱
            </span>
            Story<span>Sprout</span>
          </Link>
        </header>
        <main className="app-main">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/book/:runId/grow" element={<GrowPage />} />
            <Route path="/book/:runId" element={<ReaderPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
