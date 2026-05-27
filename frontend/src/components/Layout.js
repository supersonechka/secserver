import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import StatisticsModule from './StatisticsModule'; // импорт одной статистики для всех

const Layout = ({ children }) => {
  const { user, logout, canEdit, isAdmin } = useAuth();
  const location = useLocation();
  
  const isHomePage = location.pathname === '/';

  return (
    <div className="app">
      <header className="header">
        <div className="container">
          <Link to="/" className="logo">
            <span className="logo-line">Физическая</span>
            <span className="logo-line">Безопасность</span>
          </Link>
          <nav className="nav">
            <Link to="/passes" className="nav-link">Пропуска</Link>
            <Link to="/access-journal" className="nav-link">Журнал</Link>
            {canEdit() && (
              <Link to="/checkpoint" className="nav-link">КПП</Link>
            )}
            <Link to="/" className="nav-link">Объекты</Link>
            <Link to="/incidents" className="nav-link">Инциденты</Link>
            {isAdmin() && (
              <Link to="/employees" className="nav-link">Сотрудники</Link>
            )}
            {canEdit() && (
              <Link to="/add" className="nav-link add-btn">+ Объект</Link>
            )}
            {canEdit() && (
              <Link to="/incidents/new" className="nav-link add-btn">+ Инцидент</Link>
            )}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '1rem',
              marginLeft: '1rem',
              paddingLeft: '1rem',
              borderLeft: '1px solid var(--terracotta)'
            }}>
              <span style={{ fontSize: '0.875rem' }}>
                {user?.username}
                <span style={{
                  marginLeft: '0.5rem',
                  padding: '2px 8px',
                  borderRadius: '12px',
                  fontSize: '0.75rem',
                  background: user?.role === 'admin' ? 'var(--brown)' : 'var(--terracotta)',
                  color: user?.role === 'admin' ? 'white' : 'var(--dark-brown)'
                }}>
                  {user?.role === 'admin'
                    ? 'Администратор'
                    : user?.role === 'operator'
                    ? 'Оператор'
                    : 'Наблюдатель'}
                </span>
              </span>
              <Link to="/account" className="nav-link">
                Аккаунт
              </Link>
              <button
                onClick={logout}
                className="logout-btn"
              >
                Выйти
              </button>
            </div>
          </nav>
        </div>
      </header>
      <main className="main container">
        {isHomePage && <StatisticsModule />}
        {children}
      </main>
    </div>
  );
};

export default Layout;
