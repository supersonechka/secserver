import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const toDatetimeLocal = (iso) => {
  if (!iso) return '';
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};

const PassForm = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const isEdit = Boolean(id);
  const { canEdit, isAdmin } = useAuth();
  const { triggerPassesRefresh } = useRefresh();
  const { showToast } = useToast();
  const [checkpoints, setCheckpoints] = useState([]);
  const [loading, setLoading] = useState(isEdit);
  const [saving, setSaving] = useState(false);
  const [passNumber, setPassNumber] = useState('');
  const [suggestedNumbers, setSuggestedNumbers] = useState([]);
  const [form, setForm] = useState({
    holder_name: '',
    holder_type: 'сотрудник',
    pass_type: 'постоянный',
    status: 'активен',
    valid_until: '',
  });
  const [selectedCheckpointIds, setSelectedCheckpointIds] = useState([]);

  useEffect(() => {
    if (isEdit && !isAdmin()) {
      navigate('/passes', { replace: true });
    }
  }, [isEdit, isAdmin, navigate]);

  useEffect(() => {
    const init = async () => {
      try {
        const { data: cps } = await api.get('/api/passes/checkpoints');
        setCheckpoints(cps);
        if (!id) {
          setSelectedCheckpointIds([]);
        }
      } catch (err) {
        showToast(err.userMessage);
      }

      if (id) {
        setLoading(true);
        try {
          const { data } = await api.get(`/api/passes/${id}`);
          setPassNumber(data.pass_number);
          setForm({
            holder_name: data.holder_name,
            holder_type: data.holder_type,
            pass_type: data.pass_type,
            status: data.status,
            valid_until: toDatetimeLocal(data.valid_until),
          });
          const ids = data.checkpoint_ids?.length
            ? data.checkpoint_ids
            : data.checkpoint_id
              ? [data.checkpoint_id]
              : [];
          setSelectedCheckpointIds(ids);
        } catch (err) {
          showToast(err.userMessage);
          navigate('/passes');
        } finally {
          setLoading(false);
        }
      }
    };
    init();
  }, [id, navigate, showToast]);

  useEffect(() => {
    if (isEdit) return;
    const loadNumbers = async () => {
      try {
        const { data } = await api.get('/api/passes/suggest-numbers', {
          params: { pass_type: form.pass_type, count: 8 },
        });
        setSuggestedNumbers(data.suggestions || []);
        if (data.default) {
          setPassNumber(data.default);
        }
      } catch (err) {
        showToast(err.userMessage);
      }
    };
    loadNumbers();
  }, [form.pass_type, isEdit, showToast]);

  const toggleCheckpoint = (cpId) => {
    setSelectedCheckpointIds((prev) => {
      if (prev.includes(cpId)) {
        return prev.filter((x) => x !== cpId);
      }
      return [...prev, cpId];
    });
  };

  const selectAllCheckpoints = () => {
    setSelectedCheckpointIds(checkpoints.map((c) => c.id));
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (isEdit ? !isAdmin() : !canEdit()) {
      showToast('Недостаточно прав');
      return;
    }

    const checkpointIds = selectedCheckpointIds;

    if (checkpointIds.length === 0) {
      showToast('Выберите хотя бы один КПП');
      return;
    }
    if (!passNumber && !isEdit) {
      showToast('Выберите номер пропуска');
      return;
    }

    setSaving(true);
    try {
      if (isEdit) {
        const payload = {
          holder_name: form.holder_name,
          holder_type: form.holder_type,
          pass_type: form.pass_type,
          status: form.status,
          checkpoint_ids: checkpointIds,
        };
        if (form.pass_type === 'временный' && form.valid_until) {
          payload.valid_until = new Date(form.valid_until).toISOString();
        } else if (form.pass_type === 'постоянный') {
          payload.valid_until = null;
        }
        await api.put(`/api/passes/${id}`, payload);
        showToast('Пропуск обновлён', 'success');
      } else {
        const payload = {
          pass_number: passNumber,
          holder_name: form.holder_name,
          holder_type: form.holder_type,
          pass_type: form.pass_type,
          checkpoint_ids: checkpointIds,
        };
        if (form.pass_type === 'временный' && form.valid_until) {
          payload.valid_until = new Date(form.valid_until).toISOString();
        }
        await api.post('/api/passes', payload);
        showToast('Пропуск выдан', 'success');
      }
      triggerPassesRefresh();
      navigate('/passes');
    } catch (err) {
      showToast(err.userMessage);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <p className="loading-text">Загрузка...</p>;
  }

  return (
    <section className="form-container">
      <h2>{isEdit ? 'Редактирование пропуска' : 'Выдача пропуска'}</h2>
      <p className="page-subtitle">
        {isEdit
          ? 'Номер пропуска изменить нельзя. Можно обновить владельца, тип, статус, срок и список КПП.'
          : 'Выберите номер, укажите владельца и отметьте КПП, через которые разрешён проход.'}
      </p>
      <form onSubmit={onSubmit}>
        <p className="form-group">
          <label>Номер пропуска *</label>
          {isEdit ? (
            <input value={passNumber} readOnly disabled />
          ) : suggestedNumbers.length > 0 ? (
            <>
              <select
                value={passNumber}
                onChange={(e) => setPassNumber(e.target.value)}
                required
              >
                {suggestedNumbers.map((num) => (
                  <option key={num} value={num}>{num}</option>
                ))}
              </select>
              <p className="page-subtitle" style={{ marginTop: '0.35rem', fontSize: '0.85rem' }}>
                Выберите свободный номер из списка
              </p>
            </>
          ) : (
            <p className="loading-text">Подбор номера...</p>
          )}
        </p>
        <p className="form-group">
          <label>ФИО владельца *</label>
          <input
            value={form.holder_name}
            onChange={(e) => setForm({ ...form, holder_name: e.target.value })}
            required
          />
        </p>
        <p className="form-group">
          <label>Категория</label>
          <select
            value={form.holder_type}
            onChange={(e) => setForm({ ...form, holder_type: e.target.value })}
          >
            <option value="сотрудник">Сотрудник</option>
            <option value="посетитель">Посетитель</option>
          </select>
        </p>
        <p className="form-group">
          <label>Тип пропуска</label>
          <select
            value={form.pass_type}
            onChange={(e) => setForm({ ...form, pass_type: e.target.value })}
          >
            <option value="постоянный">Постоянный</option>
            <option value="временный">Временный</option>
          </select>
        </p>
        {isEdit && (
          <p className="form-group">
            <label>Статус</label>
            <select
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              <option value="активен">Активен</option>
              <option value="заблокирован">Заблокирован</option>
              <option value="истёк">Истёк</option>
            </select>
          </p>
        )}
        {form.pass_type === 'временный' && (
          <p className="form-group">
            <label>Действителен до *</label>
            <input
              type="datetime-local"
              value={form.valid_until}
              onChange={(e) => setForm({ ...form, valid_until: e.target.value })}
              required
            />
          </p>
        )}
        <div className="form-group">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <label>Разрешённые КПП *</label>
            {checkpoints.length > 1 && (
              <button
                type="button"
                className="btn btn-secondary"
                style={{ padding: '0.25rem 0.75rem', fontSize: '0.85rem' }}
                onClick={selectAllCheckpoints}
              >
                Выбрать все
              </button>
            )}
          </div>
          <p className="page-subtitle" style={{ margin: '0.25rem 0 0.75rem', fontSize: '0.85rem' }}>
            Отметьте пункты, через которые разрешён проход
          </p>
          {checkpoints.length === 0 ? (
            <p style={{ color: 'var(--terracotta)' }}>В системе нет зарегистрированных КПП</p>
          ) : (
            <div className="checkpoint-checkbox-list">
              {checkpoints.map((c) => (
                <label key={c.id} className="checkpoint-checkbox-item">
                  <input
                    type="checkbox"
                    checked={selectedCheckpointIds.includes(c.id)}
                    onChange={() => toggleCheckpoint(c.id)}
                  />
                  <span>
                    <strong>{c.name}</strong>
                    <br />
                    <small>{c.location}</small>
                  </span>
                </label>
              ))}
            </div>
          )}
          {checkpoints.length > 0 && selectedCheckpointIds.length === 0 && (
            <small style={{ color: 'var(--terracotta)' }}>Выберите хотя бы один КПП</small>
          )}
        </div>
        <p className="card-actions">
          <button
            type="submit"
            className="btn btn-primary"
            disabled={
              saving
              || selectedCheckpointIds.length === 0
              || checkpoints.length === 0
              || (!isEdit && !passNumber)
            }
          >
            {saving ? 'Сохранение...' : isEdit ? 'Сохранить изменения' : 'Выдать пропуск'}
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/passes')}>
            Отмена
          </button>
        </p>
      </form>
    </section>
  );
};

export default PassForm;
