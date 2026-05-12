import { createContext, useContext, useEffect, useState } from "react";
import client from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const bootstrapSession = async () => {
      const token = localStorage.getItem("carevault_token");
      if (!token) {
        setLoading(false);
        return;
      }

      try {
        const response = await client.get("/auth/me");
        setUser(response.data.data);
      } catch (error) {
        localStorage.removeItem("carevault_token");
        setUser(null);
      } finally {
        setLoading(false);
      }
    };

    bootstrapSession();
  }, []);

  const login = async (payload) => {
    const response = await client.post("/auth/login", payload);
    const session = response.data.data;

    localStorage.setItem("carevault_token", session.token);
    setUser(session.user);
    return session.user;
  };

  const register = async (payload) => {
    const response = await client.post("/auth/register", payload);
    return response.data.data;
  };

  const logout = () => {
    localStorage.removeItem("carevault_token");
    setUser(null);
  };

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
  return useContext(AuthContext);
}
