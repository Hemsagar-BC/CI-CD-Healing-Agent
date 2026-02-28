import { useState } from "react";
import ErrorBoundary from "./components/ErrorBoundary";
import DashboardPage from "./pages/DashboardPage";
import LandingPage from "./pages/LandingPage";

export default function App() {
  const [showDashboard, setShowDashboard] = useState(false);

  return (
    <ErrorBoundary>
      {showDashboard ? (
        <DashboardPage onBackToHome={() => setShowDashboard(false)} />
      ) : (
        <LandingPage onEnterApp={() => setShowDashboard(true)} />
      )}
    </ErrorBoundary>
  );
}
