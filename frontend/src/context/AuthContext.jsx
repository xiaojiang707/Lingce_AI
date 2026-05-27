import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { authApi } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("ai-testflow-token") || sessionStorage.getItem("ai-testflow-token");
    if (!token) {
      setLoading(false);
      return;
    }
    authApi
      .me()
      .then(setUser)
      .catch(() => {
        localStorage.removeItem("ai-testflow-token");
        sessionStorage.removeItem("ai-testflow-token");
      })
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      async login(payload, remember) {
        const data = await authApi.login(payload);
        const storage = remember ? localStorage : sessionStorage;
        storage.setItem("ai-testflow-token", data.token);
        setUser(data.user);
        return data.user;
      },
      async register(payload, remember) {
        const data = await authApi.register(payload);
        const storage = remember ? localStorage : sessionStorage;
        storage.setItem("ai-testflow-token", data.token);
        setUser(data.user);
        return data.user;
      },
      async wechatMockLogin(remember) {
        const data = await authApi.wechatMockLogin({
          code: `mock-${Date.now()}`,
          nickname: "微信测试用户",
        });
        const storage = remember ? localStorage : sessionStorage;
        storage.setItem("ai-testflow-token", data.token);
        setUser(data.user);
        return data.user;
      },
      logout() {
        localStorage.removeItem("ai-testflow-token");
        sessionStorage.removeItem("ai-testflow-token");
        setUser(null);
      },
    }),
    [user, loading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
