const ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789';
const GROUP_SIZES = [3, 5];

function randomChars(count) {
  const values = new Uint32Array(count);
  crypto.getRandomValues(values);
  return Array.from(values, (value) => ALPHABET[value % ALPHABET.length]).join('');
}

export const generateTemporaryPassword = () => GROUP_SIZES.map(randomChars).join('-');
