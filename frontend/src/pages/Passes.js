import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const Passes = () => {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ status: '', pass_type: '', search: '' });
  const { canEdit, isAdmin } = useAuth();
  const { refreshPasses } = useRefresh();
  const { showToast } = useToast();

  const [passModal, setPassModal] = useState(null);
  const [modalReason, setModalReason] = useState('');
  const [modalAdminPassword, setModalAdminPassword] = useState('');
  const [modalSubmitting, setModalSubmitting] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const params = { page: 1, limit: 50 };
      if (filters.status) params.status = filters.status;
      if (filters.pass_type) params.pass_type = filters.pass_type;
      if (filters.search) params.search = filters.search;
      const { data } = await api.get('/api/passes', { params });
      setItems(data.items);
    } catch (err) {
      showToast(err.userMessage || 'Ошибка загрузки пропусков');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [refreshPasses, filters]);

  const openBlockModal = (id) => {
    setModalReason('');
    setModalAdminPassword('');
    setPassModal({ type: 'block', id });
  };

  const openUnblockModal = (id) => {
    setModalReason('');
    setModalAdminPassword('');
    setPassModal({ type: 'unblock', id });
  };

  const openDeleteModal = (id) => {
    setModalReason('');
    setModalAdminPassword('');
    setPassModal({ type: 'delete', id });
  };

  const closePassModal = () => {
    if (modalSubmitting) return;
    setPassModal(null);
  };

  const submitPassModal = async (e) => {
    e.preventDefault();
    if (!passModal) return;
    if (passModal.type === 'block' && modalReason.trim().length < 3) {
      showToast('Укажите причину блокировки (не короче 3 символов)');
      return;
    }
    if (!modalAdminPassword) {
      showToast('Введите пароль администратора');
      return;
    }
    setModalSubmitting(true);
    try {
      if (passModal.type === 'delete') {
        await api.delete(`/api/passes/${passModal.id}`, {
          data: { admin_password: modalAdminPassword },
        });
        showToast('Пропуск удалён', 'success');
      } else if (passModal.type === 'block') {
        await api.post(`/api/passes/${passModal.id}/block`, {
          reason: modalReason.trim(),
          admin_password: modalAdminPassword,
        });
      } else {
        await api.post(`/api/passes/${passModal.id}/unblock`, {
          admin_password: modalAdminPassword,
        });
      }
      setPassModal(null);
      setModalAdminPassword('');
      setModalReason('');
      await load();
    } catch (err) {
      showToast(err.userMessage || 'Ошибка операции');
    } finally {
      setModalSubmitting(false);
    }
  };

  const handleDelete = (id) => openDeleteModal(id);

  const statusClass = (s) => {
    if (s === 'активен') return 'status-active';
    if (s === 'заблокирован') return 'status-inactive';
    return 'status-maintenance';
  };

  return (
    <section>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1>Пропуска</h1>
        </div>
        {canEdit() && (
          <Link to="/passes/new" className="btn btn-primary">Выдать пропуск</Link>
        )}
      </div>

      <div className="filters-bar">
        <input
          placeholder="Поиск по номеру или ФИО"
          value={filters.search}
          onChange={(e) => setFilters({ ...filters, search: e.target.value })}
        />
        <select value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
          <option value="">Все статусы</option>
          <option value="активен">Активен</option>
          <option value="заблокирован">Заблокирован</option>
          <option value="истёк">Истёк</option>
        </select>
        <select value={filters.pass_type} onChange={(e) => setFilters({ ...filters, pass_type: e.target.value })}>
          <option value="">Все типы</option>
          <option value="постоянный">Постоянный</option>
          <option value="временный">Временный</option>
        </select>
      </div>

      {loading ? (
        <p className="loading-text">Загрузка...</p>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>Номер</th>
              <th>Владелец</th>
              <th>Тип</th>
              <th>КПП</th>
              <th>Статус</th>
              {isAdmin() && <th>Действия</th>}
            </tr>
          </thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.id}>
                <td><strong>{p.pass_number}</strong></td>
                <td>{p.holder_name}<br /><small>{p.holder_type}</small></td>
                <td>{p.pass_type}</td>
                <td>
                  {(p.checkpoint_names && p.checkpoint_names.length > 0
                    ? p.checkpoint_names
                    : p.checkpoint_name
                      ? [p.checkpoint_name]
                      : []
                  ).map((name, idx) => (
                    <span key={`${p.id}-kpp-${idx}`} className="checkpoint-tag">{name}</span>
                  ))}
                </td>
                <td><span className={`status-badge ${statusClass(p.status)}`}>{p.status}</span></td>
                {isAdmin() && (
                  <td className="card-actions">
                    <Link to={`/passes/edit/${p.id}`} className="btn btn-secondary">
                      Редактировать
                    </Link>
                    {p.status === 'активен' && (
                      <button type="button" className="btn btn-danger" onClick={() => openBlockModal(p.id)}>Блокировать</button>
                    )}
                    {p.status === 'заблокирован' && (
                      <button type="button" className="btn btn-secondary" onClick={() => openUnblockModal(p.id)}>Разблокировать</button>
                    )}
                    <button type="button" className="btn btn-danger" onClick={() => handleDelete(p.id)}>Удалить</button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {passModal && (
        <div className="modal-overlay" role="presentation" onClick={closePassModal}>
          <div
            className="modal-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="pass-modal-title"
            onClick={(e) => e.stopPropagation()}
          >
            <h2 id="pass-modal-title">
              {passModal.type === 'block' && 'Блокировка пропуска'}
              {passModal.type === 'unblock' && 'Разблокировка пропуска'}
              {passModal.type === 'delete' && 'Удаление пропуска'}
            </h2>
            <p className="page-subtitle" style={{ marginBottom: '1rem' }}>
              {passModal.type === 'delete'
                ? 'Пропуск будет удалён без возможности восстановления.'
                : 'Для подтверждения действия введите пароль администратора'}
            </p>
            <form onSubmit={submitPassModal}>
              {passModal.type === 'block' && (
                <div className="form-group">
                  <label htmlFor="block-reason">Причина блокировки *</label>
                  <textarea
                    id="block-reason"
                    rows={3}
                    value={modalReason}
                    onChange={(e) => setModalReason(e.target.value)}
                    required
                    minLength={3}
                    placeholder="Не короче 3 символов"
                  />
                </div>
              )}
              <div className="form-group">
                <label htmlFor="admin-pw">Пароль администратора *</label>
                <input
                  id="admin-pw"
                  type="password"
                  autoComplete="off"
                  value={modalAdminPassword}
                  onChange={(e) => setModalAdminPassword(e.target.value)}
                  required
                />
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={closePassModal} disabled={modalSubmitting}>
                  Отмена
                </button>
                <button type="submit" className="btn btn-primary" disabled={modalSubmitting}>
                  {modalSubmitting && 'Подождите...'}
                  {!modalSubmitting && passModal.type === 'block' && 'Заблокировать'}
                  {!modalSubmitting && passModal.type === 'unblock' && 'Разблокировать'}
                  {!modalSubmitting && passModal.type === 'delete' && 'Удалить'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
};

export default Passes;
