export function validateEmail(email) {
  const trimmed = String(email || '').trim();
  if (!trimmed) return 'Email address is required.';
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(trimmed)) return 'Please enter a valid email address.';
  return '';
}

export function validateMobile(mobile) {
  const trimmed = String(mobile || '').trim();
  if (!trimmed) return 'Mobile number is required.';
  const digits = trimmed.replace(/\D/g, '');
  if (digits.length < 8 || digits.length > 15) {
    return 'Mobile number must contain 8 to 15 digits.';
  }
  if (!/^\+?[0-9\s\-()]{8,22}$/.test(trimmed)) {
    return 'Mobile number contains invalid characters.';
  }
  return '';
}

export function validatePassword(password) {
  const value = String(password || '');
  if (value.length < 8) return 'Password must be at least 8 characters long.';
  if (!/[A-Za-z]/.test(value) || !/\d/.test(value)) {
    return 'Password must contain at least one letter and one number.';
  }
  return '';
}

export function validatePasswordMatch(password, confirmPassword) {
  if (!confirmPassword) return 'Please confirm your password.';
  if (password !== confirmPassword) return 'Passwords do not match.';
  return '';
}
