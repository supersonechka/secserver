import { createContext, useState, useContext, useEffect, useCallback } from 'react';
import api, { setUnauthorizedHandler } from '../api/client';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user');
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      logout();
    });
  }, [logout]);

  useEffect(() => {
    const init = async () => {
      const token = localStorage.getItem('access_token');
      const saved = localStorage.getItem('user');
      if (!token) {
        setLoading(false);
        return;
      }
      if (saved) {
        try {
          setUser(JSON.parse(saved));
        } catch {
          localStorage.removeItem('user');
        }
      }
      try {
        const { data } = await api.get('/api/auth/me');
        setUser(data);
        localStorage.setItem('user', JSON.stringify(data));
      } catch {
        logout();
      } finally {
        setLoading(false);
      }
    };
    init();
  }, [logout]);

  const login = async (username, password) => {
    try {
      const { data } = await api.post('/api/auth/login', { username, password });
      localStorage.setItem('access_token', data.access_token);
      const { data: profile } = await api.get('/api/auth/me');
      localStorage.setItem('user', JSON.stringify(profile));
      setUser(profile);
      return { success: true };
    } catch (err) {
      return {
        success: false,
        error: err.userMessage || 'Ошибка входа',
      };
    }
  };

  const register = async (email, username, password, registrationCode) => {
    try {
      const { data } = await api.post('/api/auth/register', {
        email,
        username,
        password,
        registration_code: registrationCode,
      });
      return {
        success: true,
        needsVerification: true,
        email: data.email,
        message: data.message,
      };
    } catch (err) {
      return {
        success: false,
        error: err.userMessage || 'Ошибка регистрации',
      };
    }
  };

  const verifyEmail = async (email, code) => {
    try {
      const { data } = await api.post('/api/auth/verify-email', { email, code });
      localStorage.setItem('access_token', data.access_token);
      localStorage.setItem('user', JSON.stringify(data.user));
      setUser(data.user);
      return { success: true };
    } catch (err) {
      return {
        success: false,
        error: err.userMessage || 'Неверный код подтверждения',
      };
    }
  };

  const resendVerification = async (email) => {
    try {
      const { data } = await api.post('/api/auth/resend-verification', { email });
      return { success: true, message: data.message };
    } catch (err) {
      return {
        success: false,
        error: err.userMessage || 'Не удалось отправить код повторно',
      };
    }
  };

  const canEdit = () => user?.role === 'admin' || user?.role === 'operator';
  const canDelete = () => user?.role === 'admin';
  const isAdmin = () => user?.role === 'admin';
  const canView = () => user !== null;

  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        register,
        verifyEmail,
        resendVerification,
        logout,
        canEdit,
        canDelete,
        isAdmin,
        canView,
        loading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};
