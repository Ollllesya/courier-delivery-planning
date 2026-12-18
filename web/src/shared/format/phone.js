export const formatPhone = (value) => {
  const digits = String(value).replace(/\D/g, '');
  if (digits.length !== 12) return String(value);
  return `+${digits.slice(0, 3)} ${digits.slice(3, 5)} ${digits.slice(5, 8)} ${digits.slice(8, 10)} ${digits.slice(10)}`;
};

export const normalizePhone = (value) => `+${String(value).replace(/\D/g, '')}`;
