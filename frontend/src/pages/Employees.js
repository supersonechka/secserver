import { useEffect, useState } from 'react';
import api from '../api/client';
import { useToast } from '../components/Toast';

const ROLE_LABELS = {
  viewer: 'Наблюдатель',
  operator: 'Оператор',
};

const Employees = () => {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('viewer');
  const [submitting, setSubmitting] = useState(false);
  const [lastCreated, setLastCreated] = useState(null);
  const { showToast } = useToast();

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get('/api/employees');
      setItems(data);
    } catch (err) {
      showToast(err.userMessage || 'Ошибка загрузки сотрудников');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    const name = fullName.trim();
    if (name.length < 2) {
      showToast('Укажите ФИО сотрудника (не короче 2 символов)');
      return;
    }
    setSubmitting(true);
    try {
      const { data } = await api.post('/api/employees', {
        full_name: name,
        role,
      });
      setLastCreated(data);
      setFullName('');
      setRole('viewer');
      showToast('Сотрудник добавлен. Передайте ему код регистрации.');
      await load();
    } catch (err) {
      showToast(err.userMessage || 'Не удалось добавить сотрудника');
    } finally {
      setSubmitting(false);
    }
  };

  const copyCode = async (code) => {
    try {
      await navigator.clipboard.writeText(code);
      showToast('Код скопирован');
    } catch {
      showToast(`Код: ${code}`);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Удалить приглашение? Код регистрации перестанет действовать.')) {
      return;
    }
    try {
      await api.delete(`/api/employees/${id}`);
      showToast('Приглашение удалено');
      if (lastCreated?.id === id) setLastCreated(null);
      await load();
    } catch (err) {
      showToast(err.userMessage || 'Не удалось удалить');
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>Сотрудники</h1>
        <p className="page-subtitle">
          Добавьте сотрудника и выдайте ему код — он понадобится при регистрации в системе.
        </p>
      </div>

      {lastCreated && (
        <div
          style={{
            marginBottom: '1.5rem',
            padding: '1rem 1.25rem',
            background: 'var(--sand)',
            borderRadius: '8px',
            border: '1px solid var(--terracotta)',
          }}
        >
          <strong>Код для {lastCreated.full_name}:</strong>
          <code
            style={{
              display: 'block',
              margin: '0.5rem 0',
              fontSize: '1.25rem',
              letterSpacing: '0.05em',
            }}
          >
            {lastCreated.registration_code}
          </code>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => copyCode(lastCreated.registration_code)}
          >
            Скопировать код
          </button>
        </div>
      )}

      <div className="form-container" style={{ marginBottom: '2rem' }}>
        <h2>Новый сотрудник</h2>
        <form onSubmit={handleCreate}>
          <div className="form-group">
            <label htmlFor="emp-full-name">ФИО</label>
            <input
              id="emp-full-name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Иванов Иван Иванович"
              required
              minLength={2}
            />
          </div>
          <div className="form-group">
            <label htmlFor="emp-role">Роль в системе</label>
            <select
              id="emp-role"
              value={role}
              onChange={(e) => setRole(e.target.value)}
            >
              <option value="viewer">Наблюдатель</option>
              <option value="operator">Оператор</option>
            </select>
          </div>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Создание...' : 'Добавить и выдать код'}
          </button>
        </form>
      </div>

      <h2>Список приглашений</h2>
      {loading ? (
        <p>Загрузка...</p>
      ) : items.length === 0 ? (
        <p style={{ color: 'var(--brown)' }}>Пока нет добавленных сотрудников.</p>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>ФИО</th>
                <th>Код регистрации</th>
                <th>Роль</th>
                <th>Статус</th>
                <th>Дата</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {items.map((row) => (
                <tr key={row.id}>
                  <td>{row.full_name}</td>
                  <td>
                    <code>{row.registration_code}</code>
                    {!row.is_used && (
                      <button
                        type="button"
                        className="btn btn-small"
                        style={{ marginLeft: '0.5rem' }}
                        onClick={() => copyCode(row.registration_code)}
                      >
                        Копировать
                      </button>
                    )}
                  </td>
                  <td>{ROLE_LABELS[row.role] || row.role}</td>
                  <td>
                    {row.is_used ? (
                      <span className="badge badge-muted">Зарегистрирован</span>
                    ) : (
                      <span className="badge badge-active">Ожидает регистрации</span>
                    )}
                  </td>
                  <td>{new Date(row.created_at).toLocaleString('ru-RU')}</td>
                  <td>
                    {!row.is_used && (
                      <button
                        type="button"
                        className="btn btn-danger btn-small"
                        onClick={() => handleDelete(row.id)}
                      >
                        Удалить
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default Employees;
