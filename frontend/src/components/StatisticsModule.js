import { useState, useEffect } from 'react';
import api from '../api/client';
import { useRefresh } from '../contexts/RefreshContext';



const StatisticsModule = () => {
  const [stats, setStats] = useState({
    total: 0,
    active: 0,
    maintenance: 0,
    inactive: 0,
    byType: {}
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { refreshStatistics } = useRefresh();

  const loadAllStatistics = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/api/security-objects/stats');
      setStats({
        total: data.total,
        active: data.active,
        maintenance: data.maintenance,
        inactive: data.inactive,
        byType: data.by_type || {},
      });
      setError(null);
    } catch (err) {
      setError(err.userMessage || 'Ошибка загрузки статистики');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllStatistics();
  }, [refreshStatistics]);

  const getMaxValueForStatus = () => {
    const values = [stats.active, stats.maintenance, stats.inactive];
    return Math.max(...values, 1);
  };

  const getMaxValueForTypes = () => {
    const values = Object.values(stats.byType);
    return Math.max(...values, 1);
  };

  const maxStatusValue = getMaxValueForStatus();
  const maxTypeValue = getMaxValueForTypes();

  if (loading) {
    return (
      <div className="chart-container">
        <h3>Статистика объектов безопасности</h3>
        <div className="spinner-small"></div>
        <div className="loading-text-small">Загрузка статистики...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="chart-container">
        <h3>Статистика объектов безопасности</h3>
        <div className="error-message-small">{error}</div>
      </div>
    );
  }

  return (
    <div className="chart-container">
      <h3>Статистика объектов безопасности</h3>
      
      <div className="stats-summary">
        <div className="stat-card">
          <div className="stat-value">{stats.total}</div>
          <div className="stat-label">Всего объектов</div>
        </div>
        <div className="stat-card stat-active">
          <div className="stat-value">{stats.active}</div>
          <div className="stat-label">Активны</div>
        </div>
        <div className="stat-card stat-maintenance">
          <div className="stat-value">{stats.maintenance}</div>
          <div className="stat-label">На ремонте</div>
        </div>
        <div className="stat-card stat-inactive">
          <div className="stat-value">{stats.inactive}</div>
          <div className="stat-label">Неактивны</div>
        </div>
      </div>
      
      <div className="chart-title">Распределение по статусам</div>
      <div className="bar-chart">
        <div className="bar-item">
          <div className="bar-label">Активен</div>
          <div className="bar-wrapper">
            <div
              className="bar bar-active"
              style={{ width: `${(stats.active / maxStatusValue) * 100}%` }}
            >
              <span className="bar-value">{stats.active}</span>
            </div>
          </div>
        </div>
        <div className="bar-item">
          <div className="bar-label">На ремонте</div>
          <div className="bar-wrapper">
            <div
              className="bar bar-maintenance"
              style={{ width: `${(stats.maintenance / maxStatusValue) * 100}%` }}
            >
              <span className="bar-value">{stats.maintenance}</span>
            </div>
          </div>
        </div>
        <div className="bar-item">
          <div className="bar-label">Неактивен</div>
          <div className="bar-wrapper">
            <div
              className="bar bar-inactive"
              style={{ width: `${(stats.inactive / maxTypeValue) * 100}%` }}
            >
              <span className="bar-value">{stats.inactive}</span>
            </div>
          </div>
        </div>
      </div>
      
      {Object.keys(stats.byType).length > 0 && (
        <>
          <div className="chart-title">Распределение по типам объектов</div>
          <div className="bar-chart">
            {Object.entries(stats.byType).map(([type, count]) => (
              <div key={type} className="bar-item">
                <div className="bar-label">{type}</div>
                <div className="bar-wrapper">
                  <div
                    className="bar bar-type"
                    style={{ width: `${(count / maxTypeValue) * 100}%` }}
                  >
                    <span className="bar-value">{count}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};

export default StatisticsModule;
