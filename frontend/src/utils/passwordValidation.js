const WEAK_PASSWORDS = new Set([
  'password',
  'password1',
  'password123',
  '12345678',
  '123456789',
  'qwerty123',
  'admin123',
  'operator123',
  'viewer123',
]);

export function validatePasswordStrength(password) {
  const errors = [];
  if (!password || password.length < 8) {
    errors.push('не короче 8 символов');
  }
  if (!/[a-zA-Zа-яА-ЯёЁ]/.test(password)) {
    errors.push('хотя бы одна буква');
  }
  if (!/\d/.test(password)) {
    errors.push('хотя бы одна цифра');
  }
  if (!/[!@#$%^&*(),.?":{}|<>_\-\[\]\\;/+=]/.test(password)) {
    errors.push('хотя бы один специальный символ (!@#$%…)');
  }
  if (WEAK_PASSWORDS.has(password.toLowerCase())) {
    errors.push('пароль слишком простой');
  }
  return errors;
}

export function passwordRulesHint() {
  return 'Минимум 8 символов, буквы, цифры и спецсимвол (!@#$% и т.д.). Не используйте простые пароли вроде password123.';
}
