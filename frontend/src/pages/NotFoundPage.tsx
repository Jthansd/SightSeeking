import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="text-page">
      <p className="eyebrow">404</p>
      <h1>Page not found</h1>
      <p>We couldn't find that page. It may have moved, or the link may be wrong.</p>
      <div className="hero-actions not-found-actions">
        <Link to="/" className="button primary-button">
          Go to the home page
        </Link>
        <Link to="/sightings" className="button secondary-button">
          Explore sightings
        </Link>
      </div>
    </div>
  );
}
