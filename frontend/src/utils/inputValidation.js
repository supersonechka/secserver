const USERNAME_RE = /^[a-zA-Z0-9_-]{3,64}$/;
const REGISTRATION_CODE_RE = /^EMP-[A-F0-9]{6}$/i;
const SQL_PATTERN =
  /(\b(union|select|insert|update|delete|drop|alter|create|exec|execute)\b|--|\/\*|\*\/)/i;
const CONTROL_CHARS = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/;

export function validateUsername(username) {
  const v = username.trim();
  if (!USERNAME_RE.test(v)) {
    return 'Логин: только латинские буквы, цифры, дефис и подчёркивание (3–64 символа)';
  }
  return null;
}

export function validateRegistrationCode(code) {
  const v = code.trim().toUpperCase();
  if (!REGISTRATION_CODE_RE.test(v)) {
    return 'Код: формат EMP-XXXXXX';
  }
  return null;
}

export function validateSafeText(value, { fieldName = 'Поле', maxLength = 255 } = {}) {
  if (CONTROL_CHARS.test(value)) {
    return `${fieldName}: недопустимые символы`;
  }
  if (SQL_PATTERN.test(value)) {
    return `${fieldName}: недопустимые символы`;
  }
  if (value.length > maxLength) {
    return `${fieldName}: слишком длинное значение`;
  }
  return null;
}
