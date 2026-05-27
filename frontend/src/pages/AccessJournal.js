import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const AccessJournal = () => {
  const [items, setItems] = useState([]);
  const [checkpoints, setCheckpoints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('');
  const [checkpointFilter, setCheckpointFilter] = useState('');
  const [deleteModal, setDeleteModal] = useState(null);
  const [modalAdminPassword, setModalAdminPassword] = useState('');
  const [modalSubmitting, setModalSubmitting] = useState(false);
  const { refreshAccessEvents } = useRefresh();
  const { isAdmin } = useAuth();
  const { showToast } = useToast();

  const load = async () => {
    setLoading(true);
    try {
      const params = { page: 1, limit: 50 };
      if (filter === 'ok') params.allowed = true;
      if (filter === 'deny') params.allowed = false;
      if (checkpointFilter) params.checkpoint_id = Number(checkpointFilter);
      const { data } = await api.get('/api/access-events', { params });
      setItems(data.items);
    } catch (err) {
      showToast(err.userMessage);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api.get('/api/passes/checkpoints')
      .then(({ data }) => setCheckpoints(data || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [refreshAccessEvents, filter, checkpointFilter]);

  const openDeleteModal = (event) => {
    setDeleteModal(event);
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
      await api.delete(`/api/access-events/${deleteModal.id}`, {
        data: { admin_password: modalAdminPassword },
      });
      showToast('Запись удалена из журнала', 'success');
      setDeleteModal(null);
      setModalAdminPassword('');
      await load();
    } catch (err) {
      showToast(err.userMessage || 'Ошибка удаления');
    } finally {
      setModalSubmitting(false);
    }
  };

  return (
    <section>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1>Журнал проходов</h1>
          <p className="page-subtitle">Фиксация времени входа и выхода через КПП</p>
        </div>
        <Link to="/checkpoint" className="btn btn-primary">Регистрация прохода на КПП</Link>
      </div>

      <div className="filters-bar">
        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="">Все события</option>
          <option value="ok">Разрешённые</option>
          <option value="deny">Отказ / нарушение</option>
        </select>
        <select value={checkpointFilter} onChange={(e) => setCheckpointFilter(e.target.value)}>
          <option value="">Все КПП</option>
          {checkpoints.map((cp) => (
            <option key={cp.id} value={cp.id}>
              {cp.name}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <p className="loading-text">Загрузка...</p>
      ) : (
        <table className="data-table">
          <thead>
            <tr>
              <th>Время</th>
              <th>Номер</th>
              <th>Владелец</th>
              <th>КПП</th>
              <th>Направление</th>
              <th>Результат</th>
              <th>Охрана</th>
              {isAdmin() && <th>Действия</th>}
            </tr>
          </thead>
          <tbody>
            {items.map((ev) => (
              <tr key={ev.id} className={ev.allowed ? 'row-allowed' : 'row-denied'}>
                <td>{new Date(ev.event_time).toLocaleString('ru-RU')}</td>
                <td>{ev.pass_number_scanned}</td>
                <td>{ev.holder_name || '–'}</td>
                <td>{ev.checkpoint_name}</td>
                <td>{ev.direction}</td>
                <td>
                  {ev.allowed ? (
                    <span className="status-badge status-active">Разрешено</span>
                  ) : (
                    <span className="status-badge status-inactive" title={ev.denial_reason}>Отказ</span>
                  )}
                </td>
                <td>
                  {ev.guard_notified ? (
                    <Link to="/incidents" className="alert-link">Инцидент #{ev.incident_id}</Link>
                  ) : (
                    '–'
                  )}
                </td>
                {isAdmin() && (
                  <td>
                    <button
                      type="button"
                      className="btn btn-danger"
                      onClick={() => openDeleteModal(ev)}
                    >
                      Удалить
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {deleteModal && (
        <div className="modal-overlay" role="presentation" onClick={closeDeleteModal}>
          <div
            className="modal-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="journal-delete-title"
            onClick={(e) => e.stopPropagation()}
          >
            <h2 id="journal-delete-title">Удаление записи из журнала</h2>
            <p className="page-subtitle" style={{ marginBottom: '1rem' }}>
              Будет удалена запись: пропуск <strong>{deleteModal.pass_number_scanned}</strong>,{' '}
              {new Date(deleteModal.event_time).toLocaleString('ru-RU')}, {deleteModal.direction}.
              {deleteModal.incident_id && (
                <> Связанный инцидент #{deleteModal.incident_id} останется в системе.</>
              )}
            </p>
            <p className="page-subtitle" style={{ marginBottom: '1rem' }}>
              Для подтверждения введите пароль администратора
            </p>
            <form onSubmit={submitDelete}>
              <div className="form-group">
                <label htmlFor="journal-admin-pw">Пароль администратора *</label>
                <input
                  id="journal-admin-pw"
                  type="password"
                  autoComplete="off"
                  value={modalAdminPassword}
                  onChange={(e) => setModalAdminPassword(e.target.value)}
                  required
                />
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={closeDeleteModal} disabled={modalSubmitting}>
                  Отмена
                </button>
                <button type="submit" className="btn btn-danger" disabled={modalSubmitting}>
                  {modalSubmitting ? 'Подождите...' : 'Удалить запись'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
};

export default AccessJournal;
