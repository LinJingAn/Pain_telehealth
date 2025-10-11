export const AIP_BASE = process.env.NEXT_PUBLIC_AIP_BASE || 'http://82.197.92.230:8000';

export async function startSession(patientName = 'User') {
    const res = await fetch(`${AIP_BASE}/chat/start_session`, {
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
    const res = await fetch(`${AIP_BASE}/chat/message`, {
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