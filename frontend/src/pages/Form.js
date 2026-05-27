import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useRefresh } from '../contexts/RefreshContext';
import { useToast } from '../components/Toast';

const Form = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { canEdit } = useAuth();
  const { triggerListRefresh, triggerStatisticsRefresh } = useRefresh();
  const { showToast } = useToast();
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const isEditMode = Boolean(id);

  const [formData, setFormData] = useState({
    name: '',
    type: '',
    location: '',
    status: 'активен',
    personnel_count: 0,
    equipment: '',
    description: '',
  });

  useEffect(() => {
    if (id) loadObject();
  }, [id]);

  const loadObject = async () => {
    setLoading(true);
    try {
      const { data } = await api.get(`/api/security-objects/${id}`);
      setFormData({
        name: data.name || '',
        type: data.type || '',
        location: data.location || '',
        status: data.status || 'активен',
        personnel_count: data.personnel_count || 0,
        equipment: (data.equipment || []).join(', '),
        description: data.description || '',
      });
    } catch (err) {
      setError(err.userMessage || 'Ошибка загрузки');
      showToast(err.userMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!canEdit()) {
      showToast('Недостаточно прав', 'error');
      return;
    }
    if (!formData.name.trim() || !formData.type.trim() || !formData.location.trim()) {
      setError('Заполните обязательные поля');
      return;
    }

    setSaving(true);
    setError(null);
    const payload = {
      ...formData,
      personnel_count: Number(formData.personnel_count),
      equipment: formData.equipment.split(',').map((x) => x.trim()).filter(Boolean),
    };

    try {
      if (isEditMode) {
        await api.put(`/api/security-objects/${id}`, payload);
        showToast('Объект обновлён', 'success');
      } else {
        await api.post('/api/security-objects', payload);
        showToast('Объект создан', 'success');
      }
      triggerListRefresh();
      triggerStatisticsRefresh();
      navigate('/');
    } catch (err) {
      const msg = err.userMessage || 'Ошибка сохранения';
      setError(msg);
      showToast(msg);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="spinner-container">
        <div className="spinner" />
        <div className="loading-text">Загрузка...</div>
      </div>
    );
  }

  return (
    <div className="form-container">
      <h2>{isEditMode ? 'Редактирование объекта' : 'Добавление объекта'}</h2>
      {error && <div className="error-message">{error}</div>}
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label>Название *</label>
          <input name="name" value={formData.name} onChange={handleChange} required />
        </div>
        <div className="form-group">
          <label>Тип *</label>
          <select name="type" value={formData.type} onChange={handleChange} required>
            <option value="">Выберите тип</option>
            <option value="контрольно-пропускной пункт">КПП</option>
            <option value="периметральное ограждение">Периметр</option>
            <option value="охранная зона">Охранная зона</option>
            <option value="пост охраны">Пост охраны</option>
            <option value="система видеонаблюдения">Видеонаблюдение</option>
          </select>
        </div>
        <div className="form-group">
          <label>Местоположение *</label>
          <input name="location" value={formData.location} onChange={handleChange} required />
        </div>
        <div className="form-group">
          <label>Статус</label>
          <select name="status" value={formData.status} onChange={handleChange}>
            <option value="активен">Активен</option>
            <option value="на ремонте">На ремонте</option>
            <option value="неактивен">Неактивен</option>
          </select>
        </div>
        <div className="form-group">
          <label>Персонал</label>
          <input type="number" name="personnel_count" min="0" value={formData.personnel_count} onChange={handleChange} />
        </div>
        <div className="form-group">
          <label>Оборудование (через запятую)</label>
          <input name="equipment" value={formData.equipment} onChange={handleChange} />
        </div>
        <div className="form-group">
          <label>Описание</label>
          <textarea name="description" rows="4" value={formData.description} onChange={handleChange} />
        </div>
        <div className="card-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Сохранение...' : 'Сохранить'}
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/')}>Отмена</button>
        </div>
      </form>
    </div>
  );
};

export default Form;
