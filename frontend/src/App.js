import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { RefreshProvider } from './contexts/RefreshContext';
import { ToastProvider } from './components/Toast';
import { setUnauthorizedHandler } from './api/client';
import Layout from './components/Layout';
import Home from './pages/Home';
import Detail from './pages/Detail';
import Form from './pages/Form';
import Login from './pages/Login';
import Register from './pages/Register';
import Incidents from './pages/Incidents';
import IncidentForm from './pages/IncidentForm';
import Passes from './pages/Passes';
import PassForm from './pages/PassForm';
import AccessJournal from './pages/AccessJournal';
import CheckpointPass from './pages/CheckpointPass';
import Account from './pages/Account';
import Employees from './pages/Employees';
import './styles/App.css';

const ProtectedRoute = ({ children, requiredRole = null }) => {
  const { user, loading, canView } = useAuth();

  if (loading) {
    return (
      <section className="spinner-container">
        <span className="spinner" />
        <span className="loading-text">Проверка авторизации...</span>
      </section>
    );
  }

  if (!canView()) {
    return <Navigate to="/login" replace />;
  }

  if (requiredRole === 'admin' && user?.role !== 'admin') {
    return <Navigate to="/" replace />;
  }

  if (requiredRole === 'editor' && !['admin', 'operator'].includes(user?.role)) {
    return <Navigate to="/" replace />;
  }

  return children;
};

const AuthRedirectSetup = ({ children }) => {
  const navigate = useNavigate();
  useEffect(() => {
    setUnauthorizedHandler(() => navigate('/login', { replace: true }));
  }, [navigate]);
  return children;
};

const AppRoutes = () => (
  <BrowserRouter>
    <AuthRedirectSetup>
      <RefreshProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout>
                  <Home />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/detail/:id"
            element={
              <ProtectedRoute>
                <Layout>
                  <Detail />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/add"
            element={
              <ProtectedRoute requiredRole="editor">
                <Layout>
                  <Form />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/edit/:id"
            element={
              <ProtectedRoute requiredRole="editor">
                <Layout>
                  <Form />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/incidents"
            element={
              <ProtectedRoute>
                <Layout>
                  <Incidents />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/incidents/new"
            element={
              <ProtectedRoute requiredRole="editor">
                <Layout>
                  <IncidentForm />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/incidents/edit/:id"
            element={
              <ProtectedRoute requiredRole="editor">
                <Layout>
                  <IncidentForm />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/passes"
            element={
              <ProtectedRoute>
                <Layout>
                  <Passes />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/passes/new"
            element={
              <ProtectedRoute requiredRole="editor">
                <Layout>
                  <PassForm />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/passes/edit/:id"
            element={
              <ProtectedRoute requiredRole="admin">
                <Layout>
                  <PassForm />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/access-journal"
            element={
              <ProtectedRoute>
                <Layout>
                  <AccessJournal />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/checkpoint"
            element={
              <ProtectedRoute requiredRole="editor">
                <Layout>
                  <CheckpointPass />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/account"
            element={
              <ProtectedRoute>
                <Layout>
                  <Account />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/employees"
            element={
              <ProtectedRoute requiredRole="admin">
                <Layout>
                  <Employees />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </RefreshProvider>
    </AuthRedirectSetup>
  </BrowserRouter>
);

function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <AppRoutes />
      </ToastProvider>
    </AuthProvider>
  );
}

export default App;
