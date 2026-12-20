import { createContext, useContext, useState, useCallback } from 'react';

const KEY = 'taventra.session';
const AuthContext = createContext(null);

const readSession = () => {
  try {
    const session = JSON.parse(localStorage.getItem(KEY));

    if (session?.access_token && session?.user) {
      return session;
    }

    localStorage.removeItem(KEY);
    return null;
  } catch {
    return null;
  }
};

export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession);

  const login = useCallback((authResponse) => {
    const newSession = {
      user: authResponse.user,
      access_token: authResponse.access_token,
    };

    localStorage.setItem(KEY, JSON.stringify(newSession));
    setSession(newSession);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(KEY);
    setSession(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user: session?.user || null,
        accessToken: session?.access_token || null,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);