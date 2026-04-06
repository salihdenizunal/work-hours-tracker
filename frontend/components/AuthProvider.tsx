"use client";

import { ReactNode, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/auth";

interface AuthProviderProps {
  children: ReactNode;
  requireAuth?: boolean;
}

/**
 * AuthProvider handles auth checks and redirects
 * - requireAuth=true: Protects pages that need authentication (e.g., /dashboard)
 *   - No token -> redirects to /login
 *   - Has token -> renders content
 * - requireAuth=false: For public pages like /login or home (/), prevents access if already authenticated
 *   - No token -> renders content
 *   - Has token -> redirects to /dashboard
 */
export function AuthProvider({ children, requireAuth = false }: AuthProviderProps) {
  const router = useRouter();
  const [isAuthorized, setIsAuthorized] = useState<boolean | null>(null);

  useEffect(() => {
    const token = getToken();
    const hasToken = !!token;

    // For protected pages, require authentication
    if (requireAuth && !hasToken) {
      router.replace("/login");
      return;
    }

    // For public pages, redirect to dashboard if already authenticated
    if (!requireAuth && hasToken) {
      router.replace("/dashboard");
      return;
    }

    setIsAuthorized(true);
  }, [requireAuth, router]);

  // Don't render anything until auth check is complete
  if (isAuthorized === null) {
    return (
      <main>
        <p>Loading...</p>
      </main>
    );
  }

  return <>{children}</>;
}
