// ============================================================================
// Pain Telehealth - Frontend API Client
// Updated to match backend routes (Supabase + OpenAI)
// ============================================================================

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// ============================================================================
// Authentication API
// ============================================================================

/**
 * Start or resume session with email only (HubSpot style)
 * Endpoint: POST /auth/session
 * 
 * @param email - User email
 * @returns Session info { user_id, session_id, message }
 */
export async function startSessionByEmail(email: string) {
    const res = await fetch(`${API_BASE}/auth/session`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
    });
    
    if (!res.ok) {
        const error = await res.json().catch(() => ({ detail: 'Failed to start session' }));
        throw new Error(error.detail || 'Failed to start session');
    }
    
    return res.json();
}

/**
 * Get conversation history for email
 * Endpoint: POST /auth/history
 * 
 * @param email - User email
 * @returns History { session_id, messages: [] }
 */
export async function getHistoryByEmail(email: string) {
    const res = await fetch(`${API_BASE}/auth/history`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
    });
    
    if (!res.ok) {
        const error = await res.json().catch(() => ({ detail: 'Failed to get history' }));
        throw new Error(error.detail || 'Failed to get history');
    }
    
    return res.json();
}

// ============================================================================
// Chat API
// ============================================================================

/**
 * Send message to chatbot
 * Endpoint: POST /chat/message
 * 
 * @param sessionId - Chat session ID
 * @param message - User message text
 * @param language - Language code (default: 'pt')
 * @returns Bot response { response, session_id, action? }
 */
export async function sendMessageToBackend(
    sessionId: number, 
    message: string, 
    language: string = 'pt'
) {
    const res = await fetch(`${API_BASE}/chat/message`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
            session_id: sessionId, 
            message,
            language
        }),
    });

    if (!res.ok) {
        const error = await res.json().catch(() => ({ detail: 'Failed to send message' }));
        throw new Error(error.detail || 'Failed to send message');
    }

    return res.json();
}

// ============================================================================
// Health Check
// ============================================================================

/**
 * Check API health status
 * Endpoint: GET /auth/health
 */
export async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/auth/health`);
        return res.ok ? await res.json() : null;
    } catch {
        return null;
    }
}