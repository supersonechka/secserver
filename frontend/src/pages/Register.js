import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { validateRegistrationCode, validateUsername } from '../utils/inputValidation';
import { passwordRulesHint, validatePasswordStrength } from '../utils/passwordValidation';

const maskEmail = (email) => {
  const [local, domain] = email.split('@');
  if (!local || !domain) return 'указанный вами email';
  if (local.length <= 2) return `**@${domain}`;
  return `${local[0]}${'*'.repeat(Math.min(local.length - 2, 4))}${local.slice(-1)}@${domain}`;
};

const Register = () => {
  const [step, setStep] = useState(1);
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [registrationCode, setRegistrationCode] = useState('');
  const [verificationCode, setVerificationCode] = useState('');
  const [pendingEmail, setPendingEmail] = useState('');
  const [infoMessage, setInfoMessage] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const { register, verifyEmail, resendVerification } = useAuth();
  const navigate = useNavigate();

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setInfoMessage('');
    if (password !== passwordConfirm) {
      setError('Пароли не совпадают');
      setLoading(false);
      return;
    }
    const strength = validatePasswordStrength(password);
    if (strength.length) {
      setError(`Требования к паролю: ${strength.join('; ')}`);
      setLoading(false);
      return;
    }
    if (!registrationCode.trim()) {
      setError('Введите код регистрации, выданный администратором');
      setLoading(false);
      return;
    }
    const codeError = validateRegistrationCode(registrationCode);
    if (codeError) {
      setError(codeError);
      setLoading(false);
      return;
    }
    const usernameError = validateUsername(username);
    if (usernameError) {
      setError(usernameError);
      setLoading(false);
      return;
    }
    const result = await register(email, username, password, registrationCode.trim());
    if (result.success && result.needsVerification) {
      setPendingEmail(result.email);
      setInfoMessage(result.message);
      setStep(2);
    } else {
      setError(result.error);
    }
    setLoading(false);
  };

  const handleVerifySubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setInfoMessage('');
    if (!/^\d{6}$/.test(verificationCode.trim())) {
      setError('Введите 6-значный код из письма');
      setLoading(false);
      return;
    }
    const result = await verifyEmail(pendingEmail, verificationCode.trim());
    if (result.success) {
      navigate('/');
    } else {
      setError(result.error);
    }
    setLoading(false);
  };

  const handleResend = async () => {
    setResending(true);
    setError('');
    const result = await resendVerification(pendingEmail);
    if (result.success) {
      setInfoMessage(result.message);
    } else {
      setError(result.error);
    }
    setResending(false);
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'linear-gradient(135deg, var(--cream) 0%, var(--sand) 100%)' }}>
      <div className="form-container" style={{ maxWidth: '420px', margin: 0 }}>
        <h1 style={{ textAlign: 'center', color: 'var(--dark-brown)' }}>Регистрация</h1>

        {step === 1 ? (
          <>
            <p style={{ textAlign: 'center', color: 'var(--brown)', marginBottom: '1rem' }}>
              Нужен код от администратора и ваш email — на него придёт код подтверждения
            </p>
            <p style={{ fontSize: '0.85rem', color: 'var(--brown)', marginBottom: '1rem' }}>{passwordRulesHint()}</p>
            {error && <div className="error-message">{error}</div>}
            <form onSubmit={handleRegisterSubmit}>
              <div className="form-group">
                <label>Код регистрации</label>
                <input
                  value={registrationCode}
                  onChange={(e) => setRegistrationCode(e.target.value)}
                  placeholder="EMP-XXXXXX"
                  required
                  minLength={4}
                  autoComplete="off"
                  style={{ textTransform: 'uppercase' }}
                />
              </div>
              <div className="form-group">
                <label>Email</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
              </div>
              <div className="form-group">
                <label>Логин</label>
                <input value={username} onChange={(e) => setUsername(e.target.value)} required minLength={3} />
              </div>
              <div className="form-group">
                <label>Пароль</label>
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={8}
                  autoComplete="new-password"
                />
              </div>
              <div className="form-group">
                <label>Повторите пароль</label>
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={passwordConfirm}
                  onChange={(e) => setPasswordConfirm(e.target.value)}
                  required
                  minLength={8}
                  autoComplete="new-password"
                />
              </div>
              <div style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <input
                  type="checkbox"
                  id="showPasswordRegister"
                  checked={showPassword}
                  onChange={(e) => setShowPassword(e.target.checked)}
                  style={{ width: '18px', height: '18px', cursor: 'pointer', accentColor: 'var(--brown)' }}
                />
                <label htmlFor="showPasswordRegister" style={{ cursor: 'pointer', fontSize: '0.875rem', color: 'var(--dark-brown)', userSelect: 'none' }}>
                  Показать пароль
                </label>
              </div>
              <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
                {loading ? 'Отправка...' : 'Продолжить'}
              </button>
            </form>
          </>
        ) : (
          <>
            <p style={{ textAlign: 'center', color: 'var(--brown)', marginBottom: '1rem' }}>
              На <strong>{maskEmail(pendingEmail)}</strong> отправлен 6-значный код. Введите его ниже.
            </p>
            {infoMessage && (
              <div style={{ marginBottom: '1rem', padding: '0.75rem', background: 'var(--sand)', borderRadius: '8px', fontSize: '0.9rem' }}>
                {infoMessage}
              </div>
            )}
            {error && <div className="error-message">{error}</div>}
            <form onSubmit={handleVerifySubmit}>
              <div className="form-group">
                <label>Код из письма</label>
                <input
                  value={verificationCode}
                  onChange={(e) => setVerificationCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  placeholder="123456"
                  required
                  minLength={6}
                  maxLength={6}
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  style={{ letterSpacing: '0.3em', fontSize: '1.25rem', textAlign: 'center' }}
                />
              </div>
              <button type="submit" className="btn btn-primary" style={{ width: '100%', marginBottom: '0.75rem' }} disabled={loading}>
                {loading ? 'Проверка...' : 'Подтвердить и войти'}
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ width: '100%', marginBottom: '0.75rem' }}
                disabled={resending}
                onClick={handleResend}
              >
                {resending ? 'Отправка...' : 'Отправить код повторно'}
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                style={{ width: '100%' }}
                onClick={() => {
                  setStep(1);
                  setVerificationCode('');
                  setError('');
                  setInfoMessage('');
                }}
              >
                Назад к форме
              </button>
            </form>
          </>
        )}

        <p style={{ textAlign: 'center', marginTop: '1rem' }}>
          <Link to="/login">Уже есть аккаунт? Войти</Link>
        </p>
      </div>
    </div>
  );
};

export default Register;
