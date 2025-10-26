export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function sendOTPToEmail(email: string) {
  const res = await fetch(`${API_BASE}/auth/send-otp`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, language: "pt" }),
  });

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Failed to send OTP" }));
    throw new Error(error.detail || "Failed to send OTP");
  }

  return res.json();
}

export async function verifyOTP(email: string, otp: string) {
  const res = await fetch(`${API_BASE}/auth/verify-otp`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, otp_code: otp }),
  });

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Failed to start session" }));
    throw new Error(error.detail || "Failed to start session");
  }

  return res.json();
}

export async function getHistoryBySessionId(sessionId: number) {
  const res = await fetch(`${API_BASE}/auth/history/${sessionId}`, {
    method: "GET",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Failed to get history" }));
    throw new Error(error.detail || "Failed to get history");
  }

  return res.json();
}

export async function sendMessageToBackend(
  sessionId: number,
  message: string,
  language: string = "pt"
) {
  const res = await fetch(`${API_BASE}/chat/message`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      session_id: sessionId,
      message,
      language,
    }),
  });

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Failed to send message" }));
    throw new Error(error.detail || "Failed to send message");
  }

  return res.json();
}

export async function deleteSession(sessionId: number) {
  const res = await fetch(`${API_BASE}/auth/session/${sessionId}`, {
    method: "DELETE",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Failed to delete session" }));
    throw new Error(error.detail || "Failed to delete session");
  }

  return res.json();
}

export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/auth/health`);
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}
