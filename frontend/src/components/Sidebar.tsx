import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/authContext";
import "./Sidebar.css";

// Main navigation, in menu order. NavLink marks the current page.
const NAV_LINKS = [
  { to: "/sightings", label: "Explore" },
  { to: "/species", label: "Species" },
  { to: "/finder", label: "Finder" },
  { to: "/hunting-seasons", label: "Hunting Seasons" },
  { to: "/stats", label: "Stats" },
  { to: "/blog", label: "Blog" },
  { to: "/about", label: "About Us" },
  { to: "/instructions", label: "Instructions" },
  { to: "/links", label: "Links" },
];

type Props = {
  isOpen: boolean;
  onToggle: () => void;
  onClose: () => void;
};

export default function Sidebar({ isOpen, onToggle, onClose }: Props) {
  const navigate = useNavigate();
  const { user, loading, logout } = useAuth();

  return (
    <nav className="top-nav">
      <div className="nav-inner">
        <Link to="/" className="nav-brand" onClick={onClose}>
          Sight Seeking
        </Link>

        <button
          className="mobile-menu-toggle"
          onClick={onToggle}
          aria-label={isOpen ? "Close menu" : "Open menu"}
        >
          {isOpen ? "✕" : "☰"}
        </button>

        <div className={`nav-links ${isOpen ? "open" : ""}`}>
          {NAV_LINKS.map(({ to, label }) => (
            <NavLink key={to} to={to} onClick={onClose}>
              {label}
            </NavLink>
          ))}

          {/* Hidden while a saved login is being checked, to avoid a flicker */}
          {!loading &&
            (user ? (
              <>
                <NavLink to="/my-sightings" onClick={onClose}>
                  My Sightings
                </NavLink>

                <span className="nav-user">Hi, {user.username}</span>
                <button
                  className="nav-logout-button"
                  onClick={async () => {
                    onClose();
                    await logout();
                    navigate("/");
                  }}
                >
                  Log Out
                </button>
              </>
            ) : (
              <>
                <Link to="/login" onClick={onClose}>
                  Log In
                </Link>
                <Link to="/signup" onClick={onClose}>
                  Sign Up
                </Link>
              </>
            ))}

          <button
            className="nav-report-button"
            onClick={() => {
              onClose();
              navigate("/report");
            }}
          >
            Report a Sighting
          </button>
        </div>
      </div>
    </nav>
  );
}
