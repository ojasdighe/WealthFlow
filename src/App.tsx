import React, { useEffect, useState, useRef, useCallback } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import Layout from "./components/Layout/Layout";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import Clients from "./pages/Clients";
// import StockAnalysis from "./pages/StockAnalysis";
import FundAnalysis from "./pages/FundAnalysis";
import MutualFundScreener from "./pages/MutualFundScreener"; // New import
import Performance from "./pages/Performance";
import Goals from "./pages/Goals";
import Reports from "./pages/Reports";
import AIInsights from "./pages/AIInsights";
import Alerts from "./pages/Alerts";
import News from "./pages/News";
import GlobalMarkets from "./pages/GlobalMarkets";



// 🔐 Protected Route
const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return isAuthenticated ? <>{children}</> : <Navigate to="/login" replace />;
};

// 📌 All Routes
const AppRoutes = () => {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Initializing application...</p>
        </div>
      </div>
    );
  }

  return (
    <Routes>
      <Route
        path="/login"
        element={isAuthenticated ? <Navigate to="/" replace /> : <Login />}
      />
      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="clients" element={<Clients />} />
        <Route
          path="portfolios"
          element={
            <div className="p-6">
              <h1 className="text-2xl font-bold">Portfolios - Coming Soon</h1>
            </div>
          }
        />
        <Route path="funds" element={<FundAnalysis />} />
        <Route path="mf-screener" element={<MutualFundScreener />} />
        {/* <Route path="stock-analysis" element={<StockAnalysis />} /> */}
        <Route path="trading-dashboard" element={<GlobalMarkets />} />
        <Route path="performance" element={<Performance />} />
        <Route path="goals" element={<Goals />} />
        <Route path="news" element={<News />} />
        <Route path="reports" element={<Reports />} />
        <Route path="insights" element={<AIInsights />} />
        <Route
          path="analytics"
          element={
            <div className="p-6">
              <h1 className="text-2xl font-bold">Analytics - Coming Soon</h1>
            </div>
          }
        />
        <Route path="alerts" element={<Alerts />} />
        <Route
          path="settings"
          element={
            <div className="p-6">
              <h1 className="text-2xl font-bold">Settings - Coming Soon</h1>
            </div>
          }
        />
      </Route>
    </Routes>
  );
};

function App() {
  return (
    <Router>
      <AuthProvider>
        <div className="min-h-screen bg-gray-50">
          <AppRoutes />
        </div>
      </AuthProvider>
    </Router>
  );
}

export default App;