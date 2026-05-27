import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const CheckpointPass = () => {
  const navigate = useNavigate();
  const { canEdit } = useAuth();
  const { triggerAccessEventsRefresh, triggerIncidentsRefresh } = useRefresh();
  const { showToast } = useToast();
  const [passes, setPasses] = useState([]);
  const [checkpoints, setCheckpoints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [lastResult, setLastResult] = useState(null);
  const [form, setForm] = useState({
    pass_number: '',
    checkpoint_id: '',
    direction: 'вход',
  });

  useEffect(() => {
    if (!canEdit()) {
      showToast('Регистрация прохода доступна оператору и администратору');
      navigate('/access-journal');
      return;
    }

    const load = async () => {
      setLoading(true);
      try {
        const [passesRes, checkpointsRes] = await Promise.all([
          api.get('/api/passes', { params: { limit: 100 } }),
          api.get('/api/passes/checkpoints'),
        ]);
        const items = passesRes.data.items || [];
        const cps = checkpointsRes.data || [];
        setPasses(items);
        setCheckpoints(cps);
        setForm((f) => ({
          ...f,
          pass_number: items[0]?.pass_number || '',
          checkpoint_id: cps[0]?.id ? String(cps[0].id) : '',
        }));
      } catch (err) {
        showToast(err.userMessage);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [canEdit, navigate, showToast]);

  const selectedPass = useMemo(
    () => passes.find((p) => p.pass_number === form.pass_number),
    [passes, form.pass_number]
  );

  const allowedCheckpointIds = useMemo(() => {
    if (!selectedPass) return [];
    if (selectedPass.checkpoint_ids?.length) return selectedPass.checkpoint_ids;
    return selectedPass.checkpoint_id ? [selectedPass.checkpoint_id] : [];
  }, [selectedPass]);

  const allowedCheckpointLabel = useMemo(() => {
    if (!selectedPass) return '';
    if (selectedPass.checkpoint_names?.length) {
      return selectedPass.checkpoint_names.join(', ');
    }
    return selectedPass.checkpoint_name || '';
  }, [selectedPass]);

  const selectedCheckpoint = useMemo(
    () => checkpoints.find((c) => String(c.id) === String(form.checkpoint_id)),
    [checkpoints, form.checkpoint_id]
  );

  const checkpointMismatch = useMemo(() => {
    if (!form.checkpoint_id || allowedCheckpointIds.length === 0) return false;
    return !allowedCheckpointIds.includes(Number(form.checkpoint_id));
  }, [form.checkpoint_id, allowedCheckpointIds]);

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!form.pass_number) {
      showToast('Выберите пропуск из списка');
      return;
    }
    if (!form.checkpoint_id) {
      showToast('Выберите КПП, на котором регистрируется проход');
      return;
    }

    try {
      const { data } = await api.post('/api/access-events/register', {
        pass_number: form.pass_number,
        checkpoint_id: Number(form.checkpoint_id),
        direction: form.direction,
      });
      setLastResult(data);
      triggerAccessEventsRefresh();
      triggerIncidentsRefresh();
      if (data.allowed) {
        showToast(`Проход разрешён: ${form.direction}`, 'success');
      } else {
        showToast(
          `Отказ. Охрана оповещена (инцидент #${data.incident_id || 'создан'}). ${data.denial_reason}`,
          'error'
        );
      }
    } catch (err) {
      showToast(err.userMessage);
    }
  };

  const statusLabel = (status) => {
    if (status === 'активен') return 'активен';
    if (status === 'заблокирован') return 'заблокирован';
    return status;
  };

  return (
    <section className="form-container" style={{ maxWidth: '560px' }}>
      <h2>КПП – регистрация прохода</h2>
      <p className="page-subtitle">
        Выберите пропуск, укажите КПП, на котором происходит проход, и направление.
        Если КПП не входит в список, разрешённый для пропуска, доступ будет отклонён и создан инцидент.
      </p>
      <form onSubmit={onSubmit}>
        <p className="form-group">
          <label>Пропуск *</label>
          {loading ? (
            <p className="loading-text">Загрузка...</p>
          ) : passes.length === 0 ? (
            <p className="page-subtitle" style={{ color: 'var(--terracotta)' }}>
              Нет выданных пропусков. Сначала оформите пропуск в разделе «Пропуска».
            </p>
          ) : (
            <select
              value={form.pass_number}
              onChange={(e) => setForm({ ...form, pass_number: e.target.value })}
              required
            >
              {passes.map((p) => (
                <option key={p.id} value={p.pass_number}>
                  {p.pass_number} – {p.holder_name} ({statusLabel(p.status)})
                </option>
              ))}
            </select>
          )}
          {allowedCheckpointLabel && (
            <p className="page-subtitle" style={{ marginTop: '0.35rem', fontSize: '0.85rem' }}>
              По пропуску разрешены: {allowedCheckpointLabel}
            </p>
          )}
        </p>

        <p className="form-group">
          <label>КПП (где регистрируется проход) *</label>
          {checkpoints.length === 0 ? (
            <p className="page-subtitle" style={{ color: 'var(--terracotta)' }}>
              В системе нет зарегистрированных КПП
            </p>
          ) : (
            <select
              value={form.checkpoint_id}
              onChange={(e) => setForm({ ...form, checkpoint_id: e.target.value })}
              required
            >
              {checkpoints.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} — {c.location}
                </option>
              ))}
            </select>
          )}
          {checkpointMismatch && selectedCheckpoint && (
            <p style={{ marginTop: '0.5rem', color: 'var(--terracotta)', fontSize: '0.85rem' }}>
              Внимание: «{selectedCheckpoint.name}» не входит в разрешённые КПП для этого пропуска.
              Проход будет зарегистрирован как отказ.
            </p>
          )}
        </p>

        <p className="form-group">
          <label>Направление *</label>
          <select value={form.direction} onChange={(e) => setForm({ ...form, direction: e.target.value })}>
            <option value="вход">Вход</option>
            <option value="выход">Выход</option>
          </select>
        </p>
        <button
          type="submit"
          className="btn btn-primary"
          style={{ width: '100%' }}
          disabled={!form.pass_number || !form.checkpoint_id || passes.length === 0 || checkpoints.length === 0}
        >
          Зарегистрировать проход
        </button>
      </form>

      {lastResult && (
        <div
          className={`result-box ${lastResult.allowed ? 'result-ok' : 'result-deny'}`}
          style={{ marginTop: '1.5rem' }}
        >
          <h3>{lastResult.allowed ? 'Доступ разрешён' : 'Доступ запрещён'}</h3>
          {lastResult.checkpoint_name && (
            <p>КПП: {lastResult.checkpoint_name}</p>
          )}
          {!lastResult.allowed && (
            <>
              <p>{lastResult.denial_reason}</p>
              {lastResult.guard_notified && (
                <p className="alert-text">
                  Охрана оповещена – создан инцидент.{' '}
                  <button type="button" className="btn btn-secondary" onClick={() => navigate('/incidents')}>
                    Перейти к инцидентам
                  </button>
                </p>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
};

export default CheckpointPass;
