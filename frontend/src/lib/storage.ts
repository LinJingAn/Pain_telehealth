const LOCAL_STORAGE_KEYS = {
  USER_MEMORY: 'userMemory',
  IS_EXPANDED: 'isExpanded',
  USER_PREFERENCES: 'userPreferences',
  USER_EMAIL: 'userEmail',
  USER_ID: 'userId',
} as const;

const SESSION_STORAGE_KEYS = {
  CHAT_LOG: 'chatLog',
  SESSION_ID: 'sessionId',
  CURRENT_MESSAGE: 'currentMessage',
} as const;

export const persistentStorage = {
  setUserMemory: (data: any): void => {
    try {
      localStorage.setItem(LOCAL_STORAGE_KEYS.USER_MEMORY, JSON.stringify(data));
    } catch (error) {
      console.error('Failed to save user memory:', error);
    }
  },

  getUserMemory: (): any => {
    try {
      const data = localStorage.getItem(LOCAL_STORAGE_KEYS.USER_MEMORY);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error('Failed to load user memory:', error);
      return null;
    }
  },

  setIsExpanded: (isExpanded: boolean): void => {
    try {
      localStorage.setItem(LOCAL_STORAGE_KEYS.IS_EXPANDED, JSON.stringify(isExpanded));
    } catch (error) {
      console.error('Failed to save expansion state:', error);
    }
  },

  getIsExpanded: (): boolean | null => {
    try {
      const data = localStorage.getItem(LOCAL_STORAGE_KEYS.IS_EXPANDED);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error('Failed to load expansion state:', error);
      return null;
    }
  },

  setUserPreferences: (preferences: any): void => {
    try {
      localStorage.setItem(LOCAL_STORAGE_KEYS.USER_PREFERENCES, JSON.stringify(preferences));
    } catch (error) {
      console.error('Failed to save user preferences:', error);
    }
  },

  getUserPreferences: (): any => {
    try {
      const data = localStorage.getItem(LOCAL_STORAGE_KEYS.USER_PREFERENCES);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error('Failed to load user preferences:', error);
      return null;
    }
  },

  setUserEmail: (email: string): void => {
    try {
      localStorage.setItem(LOCAL_STORAGE_KEYS.USER_EMAIL, email);
    } catch (error) {
      console.error('Failed to save user email:', error);
    }
  },

  getUserEmail: (): string | null => {
    try {
      return localStorage.getItem(LOCAL_STORAGE_KEYS.USER_EMAIL);
    } catch (error) {
      console.error('Failed to load user email:', error);
      return null;
    }
  },

  setUserId: (userId: string): void => {
    try {
      localStorage.setItem(LOCAL_STORAGE_KEYS.USER_ID, userId);
    } catch (error) {
      console.error('Failed to save user ID:', error);
    }
  },

  getUserId: (): string | null => {
    try {
      return localStorage.getItem(LOCAL_STORAGE_KEYS.USER_ID);
    } catch (error) {
      console.error('Failed to load user ID:', error);
      return null;
    }
  },

  clearAll: (): void => {
    try {
      Object.values(LOCAL_STORAGE_KEYS).forEach(key => {
        localStorage.removeItem(key);
      });
    } catch (error) {
      console.error('Failed to clear persistent storage:', error);
    }
  },
};

export const sessionStorage = {
  setChatLog: (chatLog: any[]): void => {
    try {
      window.sessionStorage.setItem(SESSION_STORAGE_KEYS.CHAT_LOG, JSON.stringify(chatLog));
    } catch (error) {
      console.error('Failed to save chat log:', error);
    }
  },

  getChatLog: (): any[] | null => {
    try {
      const data = window.sessionStorage.getItem(SESSION_STORAGE_KEYS.CHAT_LOG);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error('Failed to load chat log:', error);
      return null;
    }
  },

  setSessionId: (sessionId: number): void => {
    try {
      window.sessionStorage.setItem(SESSION_STORAGE_KEYS.SESSION_ID, JSON.stringify(sessionId));
    } catch (error) {
      console.error('Failed to save session ID:', error);
    }
  },

  getSessionId: (): number | null => {
    try {
      const data = window.sessionStorage.getItem(SESSION_STORAGE_KEYS.SESSION_ID);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error('Failed to load session ID:', error);
      return null;
    }
  },

  setCurrentMessage: (message: string): void => {
    try {
      window.sessionStorage.setItem(SESSION_STORAGE_KEYS.CURRENT_MESSAGE, message);
    } catch (error) {
      console.error('Failed to save current message:', error);
    }
  },

  getCurrentMessage: (): string | null => {
    try {
      return window.sessionStorage.getItem(SESSION_STORAGE_KEYS.CURRENT_MESSAGE);
    } catch (error) {
      console.error('Failed to load current message:', error);
      return null;
    }
  },

  clearAll: (): void => {
    try {
      Object.values(SESSION_STORAGE_KEYS).forEach(key => {
        window.sessionStorage.removeItem(key);
      });
    } catch (error) {
      console.error('Failed to clear session storage:', error);
    }
  },
};

export const isStorageAvailable = (type: 'localStorage' | 'sessionStorage'): boolean => {
  try {
    const storage = type === 'localStorage' ? window.localStorage : window.sessionStorage;
    const testKey = '__storage_test__';
    storage.setItem(testKey, 'test');
    storage.removeItem(testKey);
    return true;
  } catch (error) {
    return false;
  }
};

export const clearAllStorage = (): void => {
  persistentStorage.clearAll();
  sessionStorage.clearAll();
};

