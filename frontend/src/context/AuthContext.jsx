import React, { createContext, useContext, useEffect, useState } from "react";
import {
  api,
  clearAuthSession,
  getAccessToken,
  getStoredUser,
  saveAuthSession,
} from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser());
  const [loading, setLoading] = useState(Boolean(getAccessToken()));

  useEffect(() => {
    async function hydrateUser() {
      if (!getAccessToken()) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.me();
        setUser(res.user);
        saveAuthSession(res.user, null);
      } catch {
        clearAuthSession();
        setUser(null);
      } finally {
        setLoading(false);
      }
    }
    hydrateUser();
  }, []);

  async function login(identifier, password) {
    const res = await api.login(identifier, password);
    saveAuthSession(res.user, res.tokens);
    setUser(res.user);
    return res.user;
  }

  async function register(payload) {
    const res = await api.register(payload);
    saveAuthSession(res.user, res.tokens);
    setUser(res.user);
    return res.user;
  }

  function logout() {
    clearAuthSession();
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
