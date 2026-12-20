import { API_BASE_URL } from '../../config/api';

const SESSION_KEY = 'taventra.session';

export const getAccessToken = () => {
  try {
    const session = JSON.parse(localStorage.getItem(SESSION_KEY));
    return session?.access_token || null;
  } catch {
    return null;
  }
};

async function authRequest(endpoint, options = {}) {
  const token = getAccessToken();

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      typeof data.detail === 'string'
        ? data.detail
        : 'Something went wrong. Please try again.';

    throw new Error(message);
  }

  return data;
}

export async function signup({ name, email, password }) {
  return authRequest('/auth/signup', {
    method: 'POST',
    body: JSON.stringify({ name, email, password }),
  });
}

export async function login({ email, password }) {
  return authRequest('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export async function requestPasswordReset() {
  return authRequest('/auth/password-reset-request', {
    method: 'POST',
  });
}

// Keep other services on mock data for now.
export * from '../mock/businessService';
export * from '../mock/productService';
export * from '../mock/orderService';
export * from '../mock/analyticsService';
export * from '../mock/chatbotService';