import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { authApi } from "@/lib/api";

interface User {
  id: string;
  email: string;
  role: string;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, role: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    try {
      const stored = localStorage.getItem("user");
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("auth_token"));
  // Only show loading spinner on initial mount if we have a token to validate
  const [isLoading, setIsLoading] = useState(() => !!localStorage.getItem("auth_token"));

  const logout = useCallback(() => {
    localStorage.removeItem("auth_token");
    localStorage.removeItem("user");
    setToken(null);
    setUser(null);
  }, []);

  // On mount: validate stored token via /auth/me (only runs once)
  useEffect(() => {
    const storedToken = localStorage.getItem("auth_token");
    if (!storedToken) {
      setIsLoading(false);
      return;
    }
    authApi
      .me()
      .then(({ data }) => {
        setUser(data);
        localStorage.setItem("user", JSON.stringify(data));
      })
      .catch((err) => {
        // Only clear session on auth errors; ignore network errors on startup
        if (err.response?.status === 401 || err.response?.status === 403) {
          logout();
        }
      })
      .finally(() => setIsLoading(false));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const login = async (email: string, password: string) => {
    // Step 1: authenticate and get token
    const { data } = await authApi.login(email, password);
    const t = data.access_token;
    localStorage.setItem("auth_token", t);
    setToken(t);

    // Step 2: fetch user profile inline so it's ready before navigate() is called
    const { data: userData } = await authApi.me();
    setUser(userData);
    localStorage.setItem("user", JSON.stringify(userData));
  };

  const register = async (email: string, password: string, role: string) => {
    await authApi.register(email, password, role);
  };

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
