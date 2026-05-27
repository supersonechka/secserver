import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const Home = () => {
  const [items, setItems] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [deleteModal, setDeleteModal] = useState(null);
  const [modalAdminPassword, setModalAdminPassword] = useState('');
  const [modalSubmitting, setModalSubmitting] = useState(false);
  const [filters, setFilters] = useState({ status: '', type: '', search: '' });

  const { canEdit, canDelete, user } = useAuth();
  const { refreshList } = useRefresh();
  const { showToast } = useToast();

  const load = async (pageNum = page) => {
    setLoading(true);
    try {
      const params = { page: pageNum, limit: 12, sort: '-id' };
      if (filters.status) params.status = filters.status;
      if (filters.type) params.type = filters.type;
      if (filters.search) params.search = filters.search;

      const { data } = await api.get('/api/security-objects', { params });
      setItems(data.items);
      setPage(data.page);
      setPages(data.pages);
      setTotal(data.total);
      setError(null);
    } catch (err) {
      const msg = err.userMessage || 'Ошибка загрузки данных';
      setError(msg);
      showToast(msg);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1);

  }, [refreshList, filters]);

  const openDeleteModal = (obj) => {
    setDeleteModal(obj);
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
    setDeletingId(deleteModal.id);
    try {
      await api.delete(`/api/security-objects/${deleteModal.id}`, {
        data: { admin_password: modalAdminPassword },
      });
      showToast('Объект удалён', 'success');
      setDeleteModal(null);
      setModalAdminPassword('');
      load(page);
    } catch (err) {
      showToast(err.userMessage || 'Ошибка при удалении');
    } finally {
      setModalSubmitting(false);
      setDeletingId(null);
    }
  };

  const handleDelete = (obj) => {
    if (!canDelete()) {
      showToast('У вас нет прав на удаление объектов', 'error');
      return;
    }
    openDeleteModal(obj);
  };

  const getStatusClass = (status) => {
    if (status === 'активен') return 'status-active';
    if (status === 'неактивен') return 'status-inactive';
    if (status === 'на ремонте') return 'status-maintenance';
    return 'status-active';
  };

  if (loading && items.length === 0) {
    return (
      <div className="spinner-container">
        <div className="spinner" />
        <div className="loading-text">Загрузка списка объектов...</div>
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <h1>Объекты физической безопасности</h1>
        {user && (
          <span style={{ fontSize: '0.875rem', color: 'var(--brown)' }}>
            Всего: {total} · стр. {page}/{pages}
          </span>
        )}
      </div>

      <div className="filters-bar">
        <input
          type="text"
          placeholder="Поиск по названию или адресу"
          value={filters.search}
          onChange={(e) => setFilters({ ...filters, search: e.target.value })}
        />
        <select
          value={filters.status}
          onChange={(e) => setFilters({ ...filters, status: e.target.value })}
        >
          <option value="">Все статусы</option>
          <option value="активен">Активен</option>
          <option value="на ремонте">На ремонте</option>
          <option value="неактивен">Неактивен</option>
        </select>
        <select
          value={filters.type}
          onChange={(e) => setFilters({ ...filters, type: e.target.value })}
        >
          <option value="">Все типы</option>
          <option value="контрольно-пропускной пункт">КПП</option>
          <option value="периметральное ограждение">Периметр</option>
          <option value="охранная зона">Охранная зона</option>
          <option value="пост охраны">Пост охраны</option>
          <option value="система видеонаблюдения">Видеонаблюдение</option>
        </select>
      </div>

      {error && <div className="error-message">{error}</div>}

      {items.length === 0 ? (
        <div className="empty-list">
          <p>Нет объектов по заданным фильтрам</p>
          {canEdit() && <Link to="/add" className="btn btn-primary">Добавить объект</Link>}
        </div>
      ) : (
        <div className="objects-grid">
          {items.map((obj) => (
            <div key={obj.id} className="object-card">
              <div className="card-header">
                <h3>{obj.name}</h3>
                <span className={`status-badge ${getStatusClass(obj.status)}`}>
                  {obj.status}
                </span>
              </div>
              <p className="card-detail">{obj.location}</p>
              <p className="card-detail">{obj.type}</p>
              <p className="card-detail">{obj.personnel_count} чел.</p>
              <div className="card-actions">
                <Link to={`/detail/${obj.id}`} className="btn btn-secondary">Подробнее</Link>
                {canEdit() && (
                  <Link to={`/edit/${obj.id}`} className="btn btn-primary">Редактировать</Link>
                )}
                {canDelete() && (
                  <button
                    type="button"
                    onClick={() => handleDelete(obj)}
                    className="btn btn-danger"
                    disabled={deletingId === obj.id}
                  >
                    {deletingId === obj.id ? 'Удаление...' : 'Удалить'}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {pages > 1 && (
        <div className="pagination">
          <button type="button" className="btn btn-secondary" disabled={page <= 1} onClick={() => load(page - 1)}>
            Назад
          </button>
          <span>
            {page} / {pages}
          </span>
          <button type="button" className="btn btn-secondary" disabled={page >= pages} onClick={() => load(page + 1)}>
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
            aria-labelledby="delete-object-modal-title"
          >
            <h2 id="delete-object-modal-title">Удаление объекта</h2>
            <p className="page-subtitle" style={{ marginBottom: '1rem' }}>
              Объект «{deleteModal.name}» будет удалён без возможности восстановления.
            </p>
            <form onSubmit={submitDelete}>
              <div className="form-group">
                <label htmlFor="delete-object-admin-password">Пароль администратора</label>
                <input
                  id="delete-object-admin-password"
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

export default Home;
