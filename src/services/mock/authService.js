import { delay, readTable, writeTable } from './db';

const publicUser = ({ id, name, email }) => ({ id, name, email });

export async function signup({ name, email, password }) {
  await delay();
  const users = readTable('users');
  if (users.some((u) => u.email.toLowerCase() === email.toLowerCase())) {
    throw new Error('An account with this email already exists. Try logging in.');
  }
  const user = { id: `u_${Date.now().toString(36)}`, name: name.trim(), email: email.trim(), password };
  writeTable('users', [...users, user]);
  return publicUser(user);
}

export async function login({ email, password }) {
  await delay();
  const user = readTable('users').find((u) => u.email.toLowerCase() === email.trim().toLowerCase() && u.password === password);
  if (!user) throw new Error('Incorrect email or password.');
  return publicUser(user);
}

// Always resolves, so the UI never reveals which emails have accounts.
export async function requestPasswordReset() { await delay(); return true; }
