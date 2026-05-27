import { useState } from 'react';
import api from '../api/client';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../components/Toast';
import { passwordRulesHint, validatePasswordStrength } from '../utils/passwordValidation';

const roleLabel = (role) => {
  if (role === 'admin') return 'Администратор';
  if (role === 'operator') return 'Оператор';
  return 'Наблюдатель';
};

const Account = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [form, setForm] = useState({
    current_password: '',
    new_password: '',
    new_password_confirm: '',
  });
  const [showPasswords, setShowPasswords] = useState(false);
  const [saving, setSaving] = useState(false);
  const [fieldErrors, setFieldErrors] = useState([]);

  const validateForm = () => {
    const errors = [];
    if (!form.current_password) {
      errors.push('Введите текущий пароль');
    }
    if (form.new_password !== form.new_password_confirm) {
      errors.push('Новый пароль и подтверждение не совпадают');
    }
    if (form.current_password && form.current_password === form.new_password) {
      errors.push('Новый пароль должен отличаться от текущего');
    }
    errors.push(...validatePasswordStrength(form.new_password));
    return errors;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    const errors = validateForm();
    if (errors.length) {
      setFieldErrors(errors);
      showToast(errors[0]);
      return;
    }
    setFieldErrors([]);
    setSaving(true);
    try {
      await api.post('/api/auth/change-password', form);
      setForm({ current_password: '', new_password: '', new_password_confirm: '' });
      showToast('Пароль успешно изменён', 'success');
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (typeof detail === 'string') {
        showToast(detail);
        setFieldErrors([detail]);
      } else if (Array.isArray(detail)) {
        const msg = detail.map((d) => d.msg || d).join('; ');
        showToast(msg);
        setFieldErrors([msg]);
      } else {
        showToast(err.userMessage || 'Ошибка смены пароля');
      }
    } finally {
      setSaving(false);
    }
  };

  const strengthErrors = validatePasswordStrength(form.new_password);
  const confirmMismatch =
    form.new_password_confirm && form.new_password !== form.new_password_confirm;

  return (
    <section className="form-container" style={{ maxWidth: '520px' }}>
      <h1>Управление аккаунтом</h1>
      <div className="account-info">
        <p><strong>Логин:</strong> {user?.username}</p>
        <p><strong>Email:</strong> {user?.email}</p>
        <p><strong>Роль:</strong> {roleLabel(user?.role)}</p>
      </div>

      <h2 style={{ marginTop: '1.5rem', marginBottom: '0.5rem' }}>Смена пароля</h2>
      <p className="page-subtitle" style={{ marginBottom: '1rem' }}>{passwordRulesHint()}</p>

      {fieldErrors.length > 0 && (
        <ul className="error-message" style={{ marginBottom: '1rem' }}>
          {fieldErrors.map((msg) => (
            <li key={msg}>{msg}</li>
          ))}
        </ul>
      )}

      <form onSubmit={onSubmit}>
        <p className="form-group">
          <label>Текущий пароль *</label>
          <input
            type={showPasswords ? 'text' : 'password'}
            value={form.current_password}
            onChange={(e) => setForm({ ...form, current_password: e.target.value })}
            required
            autoComplete="current-password"
          />
        </p>
        <p className="form-group">
          <label>Новый пароль *</label>
          <input
            type={showPasswords ? 'text' : 'password'}
            value={form.new_password}
            onChange={(e) => setForm({ ...form, new_password: e.target.value })}
            required
            autoComplete="new-password"
          />
          {form.new_password && strengthErrors.length > 0 && (
            <ul className="hint-list hint-warn">
              {strengthErrors.map((msg) => (
                <li key={msg}>Нужно: {msg}</li>
              ))}
            </ul>
          )}
          {form.new_password && strengthErrors.length === 0 && (
            <p className="hint-ok">Пароль соответствует требованиям</p>
          )}
        </p>
        <p className="form-group">
          <label>Повторите новый пароль *</label>
          <input
            type={showPasswords ? 'text' : 'password'}
            value={form.new_password_confirm}
            onChange={(e) => setForm({ ...form, new_password_confirm: e.target.value })}
            required
            autoComplete="new-password"
          />
          {confirmMismatch && (
            <p className="hint-warn-text">Пароли не совпадают</p>
          )}
        </p>
        <p className="form-group" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <input
            type="checkbox"
            id="showPwd"
            checked={showPasswords}
            onChange={(e) => setShowPasswords(e.target.checked)}
          />
          <label htmlFor="showPwd" style={{ margin: 0, cursor: 'pointer' }}>
            Показать пароли
          </label>
        </p>
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? 'Сохранение...' : 'Сменить пароль'}
        </button>
      </form>
    </section>
  );
};

export default Account;
