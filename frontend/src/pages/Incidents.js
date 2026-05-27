import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const Incidents = () => {
  const [items, setItems] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [deleteModal, setDeleteModal] = useState(null);
  const [modalAdminPassword, setModalAdminPassword] = useState('');
  const [modalSubmitting, setModalSubmitting] = useState(false);
  const [filters, setFilters] = useState({ status: '', level: '' });
  const { canEdit, canDelete } = useAuth();
  const { refreshIncidents } = useRefresh();
  const { showToast } = useToast();

  const load = async (p = page) => {
    setLoading(true);
    try {
      const params = { page: p, limit: 10 };
      if (filters.status) params.status = filters.status;
      if (filters.level) params.level = Number(filters.level);
      const { data } = await api.get('/api/incidents', { params });
      setItems(data.items);
      setPage(data.page);
      setPages(data.pages);
    } catch (err) {
      showToast(err.userMessage || 'Ошибка загрузки инцидентов');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refreshIncidents, filters]);

  const openDeleteModal = (inc) => {
    setDeleteModal(inc);
    setModalAdminPassword('');
  };

  const closeDeleteModal = () => {
    if (modalSubmitting) return;
    setDeleteModal(null);
    setModalAdminPassword('');
  };

  const submitDelete = async (e) => {
    e.preventDefault();
    if (!deleteModal) return;
    if (!modalAdminPassword) {
      showToast('Введите пароль администратора');
      return;
    }
    setModalSubmitting(true);
    try {
      await api.delete(`/api/incidents/${deleteModal.id}`, {
        data: { admin_password: modalAdminPassword },
      });
      showToast('Инцидент удалён', 'success');
      setDeleteModal(null);
      setModalAdminPassword('');
      load(page);
    } catch (err) {
      showToast(err.userMessage || 'Ошибка при удалении');
    } finally {
      setModalSubmitting(false);
    }
  };

  const handleDelete = (inc) => openDeleteModal(inc);

  const levelOptions = [1, 2, 3, 4, 5];

  return (
    <div>
      <h1>Инциденты физической безопасности</h1>
      <div className="filters-bar">
        <select
          value={filters.status}
          onChange={(e) => setFilters({ ...filters, status: e.target.value })}
        >
          <option value="">Все статусы</option>
          <option value="Открыт">Открыт</option>
          <option value="В работе">В работе</option>
          <option value="Закрыт">Закрыт</option>
        </select>
        <select
          value={filters.level}
          onChange={(e) => setFilters({ ...filters, level: e.target.value })}
        >
          <option value="">Все уровни</option>
          {levelOptions.map((n) => (
            <option key={n} value={n}>
              Уровень {n}
            </option>
          ))}
        </select>
      </div>
      {loading ? (
        <div className="loading-text">Загрузка...</div>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Название</th>
              <th>Тип</th>
              <th>Уровень</th>
              <th>Статус</th>
              <th>Объект</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {items.map((inc) => (
              <tr key={inc.id}>
                <td>{inc.id}</td>
                <td>{inc.title}</td>
                <td>{inc.incident_type}</td>
                <td>{inc.level}</td>
                <td>{inc.status}</td>
                <td>{inc.security_object_name || inc.security_object_id}</td>
                <td className="card-actions">
                  {canEdit() && (
                    <Link to={`/incidents/edit/${inc.id}`} className="btn btn-secondary">
                      Изменить
                    </Link>
                  )}
                  {canDelete() && (
                    <button
                      type="button"
                      className="btn btn-danger"
                      onClick={() => handleDelete(inc)}
                    >
                      Удалить
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {pages > 1 && (
        <div className="pagination">
          <button
            type="button"
            className="btn btn-secondary"
            disabled={page <= 1}
            onClick={() => load(page - 1)}
          >
            Назад
          </button>
          <span>
            {page} / {pages}
          </span>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={page >= pages}
            onClick={() => load(page + 1)}
          >
            Вперёд
          </button>
        </div>
      )}

      {deleteModal && (
        <div className="modal-overlay" onClick={closeDeleteModal} role="presentation">
          <div
            className="modal-dialog"
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-incident-modal-title"
          >
            <h2 id="delete-incident-modal-title">Удаление инцидента</h2>
            <p className="page-subtitle" style={{ marginBottom: '1rem' }}>
              Инцидент «{deleteModal.title}» будет удалён без возможности восстановления.
            </p>
            <form onSubmit={submitDelete}>
              <div className="form-group">
                <label htmlFor="delete-incident-admin-password">Пароль администратора</label>
                <input
                  id="delete-incident-admin-password"
                  type="password"
                  value={modalAdminPassword}
                  onChange={(e) => setModalAdminPassword(e.target.value)}
                  autoComplete="current-password"
                  required
                />
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={closeDeleteModal} disabled={modalSubmitting}>
                  Отмена
                </button>
                <button type="submit" className="btn btn-danger" disabled={modalSubmitting}>
                  {modalSubmitting ? 'Удаление...' : 'Удалить'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default Incidents;
