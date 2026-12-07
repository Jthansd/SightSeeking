import { useState } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import HomePage from "./pages/HomePage";
import AboutPage from "./pages/AboutPage";
import BlogPage from "./pages/BlogPage";
import Sidebar from "./components/Sidebar";
import LinksPage from "./pages/Links";
import "./App.css";
import "./AboutPage.css";
import ReportSightingPage from "./pages/ReportSightingPage";
import InstructionsPage from "./pages/InstructionsPage";
import SourceCode from "./pages/SourceCode";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import MySightingsPage from "./pages/MySightingsPage";
import EditSightingPage from "./pages/EditSightingPage";
import AuthProvider from "./auth/AuthProvider";
import ExplorePage from "./pages/ExplorePage";
import SpeciesListPage from "./pages/SpeciesListPage";
import SpeciesDetailPage from "./pages/SpeciesDetailPage";
import StatsPage from "./pages/StatsPage";
import HuntingSeasonsPage from "./pages/HuntingSeasonsPage";
import FinderPage from "./pages/FinderPage";
import NotFoundPage from "./pages/NotFoundPage";
import ScrollToTop from "./components/ScrollToTop";

export default function App() {
  const [isOpen, setIsOpen] = useState(false);

  return (
    // AuthProvider makes the logged-in user available to every page.
    <AuthProvider>
      <BrowserRouter>
        <ScrollToTop />
        <Sidebar
          isOpen={isOpen}
          onToggle={() => setIsOpen(!isOpen)}
          onClose={() => setIsOpen(false)}
        />

        <main className="page-content">
          <Routes>
            <Route path="/report" element={<ReportSightingPage />} />
            <Route path="/my-sightings" element={<MySightingsPage />} />
            <Route
              path="/my-sightings/:id/edit"
              element={<EditSightingPage />}
            />
            <Route path="/" element={<HomePage />} />
            <Route path="/sightings" element={<ExplorePage />} />
            <Route path="/species" element={<SpeciesListPage />} />
            <Route path="/species/:id" element={<SpeciesDetailPage />} />
            <Route path="/stats" element={<StatsPage />} />
            <Route path="/finder" element={<FinderPage />} />
            <Route path="/hunting-seasons" element={<HuntingSeasonsPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/blog" element={<BlogPage />} />
            <Route path="/links" element={<LinksPage />} />
            <Route path="/instructions" element={<InstructionsPage />} />
            <Route path="/source-code" element={<SourceCode />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
      </BrowserRouter>
    </AuthProvider>
  );
}
