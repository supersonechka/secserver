import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../components/Toast';

const Detail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { canEdit } = useAuth();
  const { showToast } = useToast();
  const [object, setObject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get(`/api/security-objects/${id}`);
        setObject(data);
      } catch (err) {
        setError(err.userMessage || 'Объект не найден');
      } finally {
        setLoading(false);
      }
    })();
  }, [id]);

  if (loading) return <div className="spinner-container"><div className="spinner" /><div className="loading-text">Загрузка...</div></div>;
  if (error) return <div className="error-message">{error}</div>;

  return (
    <div>
      <button type="button" onClick={() => navigate('/')} className="btn btn-secondary" style={{ marginBottom: '1rem' }}>
        Назад
      </button>
      <div className="object-card" style={{ maxWidth: '800px', margin: '0 auto' }}>
        <div className="card-header">
          <h1>{object.name}</h1>
          <span className="status-badge">{object.status}</span>
        </div>
        <div style={{ marginTop: '1rem' }}>
          <p><strong>Тип:</strong> {object.type}</p>
          <p><strong>Местоположение:</strong> {object.location}</p>
          <p><strong>Персонал:</strong> {object.personnel_count} чел.</p>
          <p><strong>Оборудование:</strong> {(object.equipment || []).join(', ')}</p>
          <p><strong>Описание:</strong> {object.description}</p>
        </div>
        {canEdit() && (
          <div className="card-actions" style={{ marginTop: '2rem' }}>
            <Link to={`/edit/${id}`} className="btn btn-primary">Редактировать</Link>
          </div>
        )}
      </div>
    </div>
  );
};

export default Detail;
