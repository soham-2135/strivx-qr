import { lazy, Suspense } from "react";
import { Link, Route, Routes } from "react-router-dom";
const Admin = lazy(() => import("./admin/Admin"));
const Customer = lazy(() => import("./customer/Customer"));
const Marketing = lazy(() => import("./marketing/Marketing"));
export default function App() {
  return (
    <Suspense fallback={<p role="status">Loading…</p>}>
      <Routes>
        <Route path="/admin/*" element={<Admin />} />
        <Route path="/r/:slug" element={<Customer />} />
        <Route path="/" element={<Marketing />} />
        <Route path="/privacy" element={<Marketing />} />
        <Route path="/terms" element={<Marketing />} />
        <Route
          path="*"
          element={
            <main className="container">
              <h1>Page not found.</h1>
              <Link to="/">Back to the website</Link>
            </main>
          }
        />
      </Routes>
    </Suspense>
  );
}
