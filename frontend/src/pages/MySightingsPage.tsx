import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { ApiError, getMySightings, deleteSighting } from "../api";
import { useAuth } from "../auth/authContext";
import SightingCard from "../components/SightingCard";
import "./MySightingsPage.css";

import {
  SIGHTING_TYPE_LABELS,
  type PersonalSightingApiResponse,
} from "../types";

type PersonalSightingsProps = {
  token: string;
  username: string;
};

type SightingsState =
  | { status: "loading" }
  | { status: "success"; sightings: PersonalSightingApiResponse[] }
  | { status: "error"; message: string };

/* =========================================================
   AUTHENTICATED PERSONAL SIGHTINGS
   ========================================================= */

function PersonalSightings({ token, username }: PersonalSightingsProps) {
  const { clearSession } = useAuth();

  const [state, setState] = useState<SightingsState>({
    status: "loading",
  });

  const [refreshKey, setRefreshKey] = useState(0);
  const [sightingToDelete, setSightingToDelete] =
    useState<PersonalSightingApiResponse | null>(null);

  const [isDeleting, setIsDeleting] = useState(false);

  const [deleteError, setDeleteError] = useState("");

  const [deleteSuccess, setDeleteSuccess] = useState("");

  const deleteControllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      deleteControllerRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    async function loadSightings() {
      try {
        const sightings = await getMySightings(token, controller.signal);

        if (!controller.signal.aborted) {
          setState({
            status: "success",
            sightings,
          });
        }
      } catch (err) {
        if (controller.signal.aborted) {
          return;
        }

        if (err instanceof ApiError && err.status === 401) {
          clearSession();
          return;
        }

        setState({
          status: "error",
          message:
            err instanceof Error
              ? err.message
              : "Unable to load your sightings.",
        });
      }
    }

    void loadSightings();

    return () => {
      controller.abort();
    };
  }, [token, clearSession, refreshKey]);

  function refreshSightings() {
    setState({ status: "loading" });
    setRefreshKey((previous) => previous + 1);
  }
  // Open the deletion confirmation.
  function requestDelete(sighting: PersonalSightingApiResponse) {
    if (isDeleting) {
      return;
    }

    setDeleteError("");
    setDeleteSuccess("");
    setSightingToDelete(sighting);
  }

  // Cancel deletion without modifying the database.
  function cancelDelete() {
    if (isDeleting) {
      return;
    }

    setSightingToDelete(null);
    setDeleteError("");
  }

  // Permanently delete the selected sighting.
  async function confirmDelete() {
    if (!sightingToDelete || isDeleting || deleteControllerRef.current) {
      return;
    }

    const sightingId = sightingToDelete.id;
    const controller = new AbortController();

    deleteControllerRef.current = controller;

    setIsDeleting(true);
    setDeleteError("");
    setDeleteSuccess("");

    try {
      await deleteSighting(sightingId, token, controller.signal);

      if (controller.signal.aborted) {
        return;
      }

      setState((previous) => {
        if (previous.status !== "success") {
          return previous;
        }

        return {
          status: "success",
          sightings: previous.sightings.filter(
            (sighting) => sighting.id !== sightingId,
          ),
        };
      });

      setSightingToDelete(null);
      setDeleteSuccess("Sighting deleted successfully.");
    } catch (err) {
      if (controller.signal.aborted) {
        return;
      }

      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        return;
      }

      setDeleteError(
        err instanceof Error ? err.message : "Unable to delete the sighting.",
      );
    } finally {
      if (deleteControllerRef.current === controller) {
        deleteControllerRef.current = null;
      }

      if (!controller.signal.aborted) {
        setIsDeleting(false);
      }
    }
  }

  const sightings = state.status === "success" ? state.sightings : [];

  const totalSightings = sightings.length;

  const publicSightings = sightings.filter(
    (sighting) => sighting.is_public,
  ).length;

  const privateSightings = sightings.filter(
    (sighting) => !sighting.is_public,
  ).length;

  return (
    <>
      <div className="report-heading">
        <p className="eyebrow">Personal Dashboard</p>

        <h1>My Sightings</h1>

        <p>Welcome, {username}. View and manage your wildlife observations.</p>

        <div className="hero-actions">
          <Link to="/report" className="button primary-button">
            Report a Sighting
          </Link>

          <button
            type="button"
            className="secondary-button"
            onClick={refreshSightings}
            disabled={
              state.status === "loading" ||
              isDeleting ||
              sightingToDelete !== null
            }
          >
            Refresh
          </button>
        </div>
      </div>
      {/* Successful deletion notification */}
      {deleteSuccess && (
        <div className="delete-success-message" role="status">
          {deleteSuccess}
        </div>
      )}

      {/* Deletion confirmation */}
      {sightingToDelete && (
        <section
          className="card delete-confirmation"
          aria-labelledby="delete-confirmation-title"
        >
          <h2 id="delete-confirmation-title">Delete this sighting?</h2>

          <p>
            Are you sure you want to delete your{" "}
            <strong>
              {sightingToDelete.common_name ||
                SIGHTING_TYPE_LABELS[sightingToDelete.sighting_type]}
            </strong>{" "}
            sighting (#{sightingToDelete.id})?
          </p>

          <p className="delete-warning">
            This action is permanent and cannot be undone. Associated comments,
            verification votes, and photo records will also be removed.
          </p>

          {deleteError && (
            <p className="form-error" role="alert">
              {deleteError}
            </p>
          )}

          <div className="delete-confirmation-actions">
            <button
              type="button"
              className="secondary-button"
              onClick={cancelDelete}
              disabled={isDeleting}
            >
              Cancel
            </button>

            <button
              type="button"
              className="danger-button-solid"
              onClick={() => void confirmDelete()}
              disabled={isDeleting}
            >
              {isDeleting ? "Deleting..." : "Confirm Deletion"}
            </button>
          </div>
        </section>
      )}
      {state.status === "loading" && (
        <div className="card" role="status">
          <p>Loading your sightings...</p>
        </div>
      )}

      {state.status === "error" && (
        <div className="card">
          <h2>Unable to load sightings</h2>

          <p className="form-error" role="alert">
            {state.message}
          </p>

          <button
            type="button"
            className="secondary-button"
            onClick={refreshSightings}
          >
            Try Again
          </button>
        </div>
      )}

      {state.status === "success" && (
        <>
          {/* Personal sighting statistics */}
          <div className="my-sightings-stats">
            <div className="stat-item">
              <span className="stat-number">{totalSightings}</span>

              <span className="stat-label">Total Sightings</span>
            </div>

            <div className="stat-item">
              <span className="stat-number">{publicSightings}</span>

              <span className="stat-label">Public Sightings</span>
            </div>

            <div className="stat-item">
              <span className="stat-number">{privateSightings}</span>

              <span className="stat-label">Private Sightings</span>
            </div>
          </div>

          <section className="my-sightings-section">
            <div className="section-heading">
              <h2>Your Observations</h2>
            </div>

            {sightings.length === 0 ? (
              <div className="card login-required">
                <h2>No sightings yet</h2>

                <p>
                  Your reported sightings will appear here. Start by reporting
                  your first observation.
                </p>

                <div className="hero-actions">
                  <Link to="/report" className="button primary-button">
                    Report Your First Sighting
                  </Link>
                </div>
              </div>
            ) : (
              <div className="my-sightings-grid">
                {sightings.map((sighting) => (
                  <div key={sighting.id} className="personal-sighting">
                    <div className="personal-sighting-meta">
                      <span className="personal-sighting-id">
                        Sighting #{sighting.id}
                      </span>

                      <span
                        className={
                          sighting.is_public
                            ? "visibility-label visibility-public"
                            : "visibility-label visibility-private"
                        }
                      >
                        {sighting.is_public ? "Public" : "Private"}
                      </span>
                    </div>

                    {sighting.sighting_type === "ANIMAL" ? (
                      <SightingCard sighting={sighting} />
                    ) : (
                      <article className="card sighting-card">
                        <h3>{SIGHTING_TYPE_LABELS[sighting.sighting_type]}</h3>

                        <p>
                          {sighting.notes ||
                            sighting.description ||
                            "No description provided."}
                        </p>

                        <div className="sighting-details">
                          <div className="sighting-detail">
                            <span className="detail-label">Observed</span>

                            <strong>
                              {sighting.observed_at
                                ? new Date(
                                    sighting.observed_at,
                                  ).toLocaleString()
                                : "Not recorded"}
                            </strong>
                          </div>

                          <div className="sighting-detail">
                            <span className="detail-label">Location</span>

                            <strong>
                              {Number(sighting.locationLatitude).toFixed(4)}
                              {", "}
                              {Number(sighting.locationLongitude).toFixed(4)}
                            </strong>
                          </div>
                        </div>
                      </article>
                    )}

                    <div className="personal-sighting-actions">
                      {sighting.sighting_type === "ANIMAL" &&
                        !sightingToDelete &&
                        !isDeleting && (
                          <Link
                            to={`/my-sightings/${sighting.id}/edit`}
                            className="button secondary-button"
                            aria-label={`Edit sighting ${sighting.id}`}
                          >
                            Edit Sighting
                          </Link>
                        )}

                      <button
                        type="button"
                        className="button danger-button"
                        onClick={() => requestDelete(sighting)}
                        disabled={isDeleting || sightingToDelete !== null}
                        aria-label={`Delete sighting ${sighting.id}`}
                      >
                        Delete Sighting
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}

/* =========================================================
   MY SIGHTINGS PAGE — AUTHENTICATION GATE
   ========================================================= */

export default function MySightingsPage() {
  const { user, token, loading } = useAuth();

  return (
    <div className="report-page my-sightings-page">
      <div className="report-container">
        {loading ? (
          <div className="card" role="status">
            <p>Checking your session...</p>
          </div>
        ) : !user || !token ? (
          <>
            <div className="report-heading">
              <p className="eyebrow">Personal Dashboard</p>
              <h1>My Sightings</h1>
            </div>

            <div className="card login-required">
              <h2>Log in to view your sightings</h2>

              <p>
                You must be logged in to view and manage your personal wildlife
                observations.
              </p>

              <div className="hero-actions">
                <Link
                  to="/login"
                  state={{ from: "/my-sightings" }}
                  className="button primary-button"
                >
                  Log In
                </Link>

                <Link
                  to="/signup"
                  state={{ from: "/my-sightings" }}
                  className="button secondary-button"
                >
                  Sign Up
                </Link>
              </div>
            </div>
          </>
        ) : (
          <PersonalSightings
            key={`${user.id}:${token}`}
            token={token}
            username={user.username}
          />
        )}
      </div>
    </div>
  );
}
