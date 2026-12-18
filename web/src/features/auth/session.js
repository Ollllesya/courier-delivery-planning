const TOKEN_KEY = 'marshrut-token';
const USER_KEY = 'marshrut-user';

export const getToken = () => sessionStorage.getItem(TOKEN_KEY);

export function getUser() {
  try {
    return JSON.parse(sessionStorage.getItem(USER_KEY));
  } catch {
    return null;
  }
}

export function saveSession({ accessToken, user }) {
  sessionStorage.setItem(TOKEN_KEY, accessToken);
  sessionStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(USER_KEY);
}
