import { Link } from "react-router-dom";
import { usePageTitle } from "../usePageTitle";

export default function NotFound() {
  usePageTitle("Page not found");
  return (
    <div className="py-16 text-center">
      <h1 className="text-3xl">This page does not exist</h1>
      <p className="mt-2 text-muted">The address may be mistyped, or the page was moved.</p>
      <Link to="/" className="btn btn-primary mt-5">Go to the dashboard</Link>
    </div>
  );
}
