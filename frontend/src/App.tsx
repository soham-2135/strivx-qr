import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
const Admin = lazy(() => import("./admin/Admin"));
const Customer = lazy(() => import("./customer/Customer"));
function Home() {
  return (
    <main className="container">
      <p className="eyebrow">STRIVX / FOUNDATIONS</p>
      <h1>
        Your experience.
        <br />
        Your words.
      </h1>
      <p>Review drafting for genuine customer experiences.</p>
    </main>
  );
}
export default function App() {
  return (
    <Suspense fallback={<p role="status">Loading…</p>}>
      <Routes>
        <Route path="/admin/*" element={<Admin />} />
        <Route path="/r/:slug" element={<Customer />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </Suspense>
  );
}
