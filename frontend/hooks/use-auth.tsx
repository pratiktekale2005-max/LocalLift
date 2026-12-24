"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  ApiError,
  authApi,
  type AuthMeData,
  type MembershipSummary,
  type UserProfile,
} from "@/lib/api";

interface AuthContextValue {
  user: UserProfile | null;
  memberships: MembershipSummary[];
  needsOnboarding: boolean;
  loading: boolean;
  apiReachable: boolean;
  setSessionData: (data: AuthMeData | null) => void;
  refreshAuth: () => Promise<AuthMeData | null>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [memberships, setMemberships] = useState<MembershipSummary[]>([]);
  const [needsOnboarding, setNeedsOnboarding] = useState(false);
  const [loading, setLoading] = useState(true);
  const [apiReachable, setApiReachable] = useState(true);

  const setSessionData = useCallback((data: AuthMeData | null) => {
    if (!data) {
      setUser(null);
      setMemberships([]);
      setNeedsOnboarding(false);
      return;
    }
    setUser(data.user);
    setMemberships(data.memberships);
    setNeedsOnboarding(data.needs_onboarding);
  }, []);

  const refreshAuth = useCallback(async (): Promise<AuthMeData | null> => {
    try {
      const data = await authApi.me();
      setApiReachable(true);
      setSessionData(data);
      return data;
    } catch (err) {
      if (err instanceof ApiError && (err.status === 0 || err.status === 503)) {
        setApiReachable(false);
      } else {
        setApiReachable(true);
      }
      setSessionData(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, [setSessionData]);

  useEffect(() => {
    void refreshAuth();
  }, [refreshAuth]);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      setSessionData(null);
    }
  }, [setSessionData]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      memberships,
      needsOnboarding,
      loading,
      apiReachable,
      setSessionData,
      refreshAuth,
      logout,
    }),
    [user, memberships, needsOnboarding, loading, apiReachable, setSessionData, refreshAuth, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
