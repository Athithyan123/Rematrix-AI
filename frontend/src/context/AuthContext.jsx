import { createContext, useCallback, useEffect, useMemo, useState } from 'react';
import { authService } from '@/services/authService';
import { getRoleHomeRoute, STORAGE_KEYS } from '@/utils/constants';

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const cached = localStorage.getItem(STORAGE_KEYS.USER);
      return cached ? JSON.parse(cached) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN));
  const [isLoading, setIsLoading] = useState(Boolean(localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN)));

  const persistSession = useCallback((authPayload) => {
    const accessToken = authPayload?.access_token;
    const refreshToken = authPayload?.refresh_token;
    const profile = authPayload?.user || null;

    if (accessToken) {
      localStorage.setItem(STORAGE_KEYS.ACCESS_TOKEN, accessToken);
      setToken(accessToken);
    }
    if (refreshToken) {
      localStorage.setItem(STORAGE_KEYS.REFRESH_TOKEN, refreshToken);
    }
    if (profile) {
      localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(profile));
      setUser(profile);
    }
  }, []);

  const clearLocalSession = useCallback(() => {
    localStorage.removeItem(STORAGE_KEYS.ACCESS_TOKEN);
    localStorage.removeItem(STORAGE_KEYS.REFRESH_TOKEN);
    localStorage.removeItem(STORAGE_KEYS.USER);
    setToken(null);
    setUser(null);
  }, []);

  const logout = useCallback(async () => {
    const activeToken = localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN);
    const refreshToken = localStorage.getItem(STORAGE_KEYS.REFRESH_TOKEN);
    try {
      if (activeToken) {
        await authService.logout(refreshToken);
      }
    } catch {
      // Clear local credentials even if server token already expired
    } finally {
      clearLocalSession();
    }
  }, [clearLocalSession]);

  const refreshProfile = useCallback(async () => {
    const profile = await authService.getCurrentUser();
    setUser(profile);
    localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(profile));
    return profile;
  }, []);

  useEffect(() => {
    let active = true;

    async function hydrateUser() {
      if (!token) {
        setIsLoading(false);
        return;
      }
      try {
        const profile = await authService.getCurrentUser();
        if (active) {
          setUser(profile);
          localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(profile));
        }
      } catch {
        if (active) {
          clearLocalSession();
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    hydrateUser();

    const handleUnauthorized = () => clearLocalSession();
    window.addEventListener('rematrix:unauthorized', handleUnauthorized);

    return () => {
      active = false;
      window.removeEventListener('rematrix:unauthorized', handleUnauthorized);
    };
  }, [token, clearLocalSession]);

  const login = useCallback(
    async (credentials) => {
      const response = await authService.login(credentials);
      persistSession(response);
      return response;
    },
    [persistSession]
  );

  const registerCustomer = useCallback(
    async (payload) => {
      const response = await authService.registerCustomer(payload);
      persistSession(response);
      return response;
    },
    [persistSession]
  );

  const registerAgent = useCallback(
    async (formData) => {
      const response = await authService.registerAgent(formData);
      persistSession(response);
      return response;
    },
    [persistSession]
  );

  const registerRecycler = useCallback(
    async (formData) => {
      const response = await authService.registerRecycler(formData);
      persistSession(response);
      return response;
    },
    [persistSession]
  );

  const value = useMemo(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(token && user),
      isLoading,
      isVerifiedAccount: user?.verification_status === 'VERIFIED',
      roleHomeRoute: getRoleHomeRoute(user),
      login,
      registerCustomer,
      registerAgent,
      registerRecycler,
      refreshProfile,
      logout,
    }),
    [
      user,
      token,
      isLoading,
      login,
      registerCustomer,
      registerAgent,
      registerRecycler,
      refreshProfile,
      logout,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
