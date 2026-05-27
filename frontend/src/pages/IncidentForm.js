import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const IncidentForm = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { canEdit } = useAuth();
  const { triggerIncidentsRefresh } = useRefresh();
  const { showToast } = useToast();
  const isEdit = Boolean(id);
  const [objects, setObjects] = useState([]);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    title: '',
    incident_type: 'Несанкционированный доступ',
    level: 3,
    status: 'Открыт',
    description: '',
    security_object_id: '',
  });

  useEffect(() => {
    const init = async () => {
      try {
        const { data } = await api.get('/api/security-objects', { params: { limit: 100 } });
        setObjects(data.items);
        if (!id && data.items.length) {
          setForm((f) => ({ ...f, security_object_id: String(data.items[0].id) }));
        }
      } catch (err) {
        showToast(err.userMessage);
      }
      if (id) {
        try {
          const { data } = await api.get(`/api/incidents/${id}`);
          setForm({
            title: data.title,
            incident_type: data.incident_type,
            level: data.level,
            status: data.status,
            description: data.description,
            security_object_id: String(data.security_object_id),
          });
        } catch (err) {
          showToast(err.userMessage);
        }
      }
    };
    init();
  }, [id, showToast]);

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!canEdit()) {
      showToast('Недостаточно прав');
      return;
    }
    const payload = {
      title: form.title,
      incident_type: form.incident_type,
      level: Number(form.level),
      status: form.status,
      description: form.description,
      security_object_id: Number(form.security_object_id),
    };
    setSaving(true);
    try {
      if (isEdit) {
        await api.put(`/api/incidents/${id}`, payload);
      } else {
        await api.post('/api/incidents', payload);
      }
      triggerIncidentsRefresh();
      showToast('Сохранено', 'success');
      navigate('/incidents');
    } catch (err) {
      showToast(err.userMessage);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="form-container">
      <h2>{isEdit ? 'Редактирование инцидента' : 'Новый инцидент'}</h2>
      <form onSubmit={onSubmit}>
        <p className="form-group">
          <label>Название *</label>
          <input
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
        </p>
        <p className="form-group">
          <label>Тип</label>
          <input
            value={form.incident_type}
            onChange={(e) => setForm({ ...form, incident_type: e.target.value })}
            required
          />
        </p>
        <p className="form-group">
          <label>Уровень 1–5</label>
          <input
            type="number"
            min="1"
            max="5"
            value={form.level}
            onChange={(e) => setForm({ ...form, level: e.target.value })}
          />
        </p>
        <p className="form-group">
          <label>Статус</label>
          <select
            value={form.status}
            onChange={(e) => setForm({ ...form, status: e.target.value })}
          >
            <option>Открыт</option>
            <option>В работе</option>
            <option>Закрыт</option>
          </select>
        </p>
        <p className="form-group">
          <label>Объект охраны *</label>
          <select
            value={form.security_object_id}
            onChange={(e) => setForm({ ...form, security_object_id: e.target.value })}
            required
          >
            {objects.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name}
              </option>
            ))}
          </select>
        </p>
        <p className="form-group">
          <label>Описание</label>
          <textarea
            rows="4"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
        </p>
        <p className="card-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Сохранение...' : 'Сохранить'}
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/incidents')}>
            Отмена
          </button>
        </p>
      </form>
    </section>
  );
};

export default IncidentForm;
