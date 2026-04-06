"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/auth";

export default function HomePage() {
  const router = useRouter();
  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    if (getToken()) {
      router.replace("/dashboard");
    } else {
      router.replace("/login");
    }
    setIsChecking(false);
  }, [router]);

  if (isChecking) {
    return (
      <main>
        <p>Loading...</p>
      </main>
    );
  }

  return null;
}
