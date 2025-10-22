export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function startSessionByEmail(email: string) {
    const res = await fetch(`${API_BASE}/session/start`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
    });
    if (!res.ok) throw new Error('Failed to start session');
    return res.json();
}

export async function getHistoryByEmail(email: string) {
    const res = await fetch(`${API_BASE}/session/history?email=${encodeURIComponent(email)}`, {
        method: 'GET',
    });
    if (!res.ok) throw new Error('Failed to get history');
    return res.json();
}

export async function startSession(patientName = 'User') {
    const res = await fetch(`${API_BASE}/chat/start_session`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ patient_name: patientName }),
    });
    if (!res.ok) throw new Error('Failed to start session');
    return res.json();
}

export  async function sendMessageToBackend(sessionId: number, text: string) {
    const res = await fetch(`${API_BASE}/chat/message`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, text, signals: {} }),
    })

    if (!res.ok) {
        const errText = await res.text();
        throw new Error(`Failed to send message: ${errText}`);
    };

    return res.json();
}