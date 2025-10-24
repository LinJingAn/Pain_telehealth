"use client";

import React, { useState, useRef, useEffect, useCallback } from "react";

import { startSessionByEmail, getHistoryByEmail, sendMessageToBackend } from "../lib/api";
import { persistentStorage, sessionStorage } from "../lib/storage";
import Notification from "../components/Notification";
import ChatHeader from "../components/ChatHeader";
import ChatMessage from "../components/ChatMessage";
import EmailInput from "../components/EmailInput";
import TypingIndicator from "../components/TypingIndicator";
import LoadingScreen from "../components/LoadingScreen";
import "../styles/chat.css";

interface ChatMessageType {
  sender: "user" | "bot";
  text: string;
  timestamp: Date;
}

interface UserMemory {
  [key: string]: any;
}

interface NotificationType {
  message: string;
  type: 'success' | 'error' | 'info';
}

export default function Home() {
  const [message, setMessage] = useState<string>("");
  const [email, setEmail] = useState<string>("");
  const [isEmailRegistered, setIsEmailRegistered] = useState<boolean>(false);
  const [chatLog, setChatLog] = useState<ChatMessageType[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [botTypingText, setBotTypingText] = useState<string>("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [userMemory, setUserMemory] = useState<UserMemory>({});
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [userId, setUserId] = useState<string | null>(null);
  const [isExpanded, setIsExpanded] = useState<boolean>(false);
  const [isInitializing, setIsInitializing] = useState<boolean>(true);
  const [notification, setNotification] = useState<NotificationType | null>(null);

  const [shouldShowWelcome, setShouldShowWelcome] = useState<boolean>(false);

  const showNotification = (message: string, type: 'success' | 'error' | 'info' = 'info') => {
    setNotification({ message, type });
  };

  useEffect(() => {
    if (notification) {
      const timer = setTimeout(() => {
        setNotification(null);
      }, 4000);
      return () => clearTimeout(timer);
    }
  }, [notification]);

  useEffect(() => {
    async function initSession() {
      try {
        const savedEmail = persistentStorage.getUserEmail();
        const savedUserId = persistentStorage.getUserId();
        const savedSessionId = sessionStorage.getSessionId();
        const savedChat = sessionStorage.getChatLog();
        
        if (savedEmail && savedUserId && savedSessionId) {
          setEmail(savedEmail);
          setUserId(savedUserId);
          setSessionId(savedSessionId);
          setIsEmailRegistered(true);
          
          if (savedChat && savedChat.length > 0) {
            setShouldShowWelcome(false);
            welcomeShownRef.current = true;
          } else {
            const historyData = await getHistoryByEmail(savedEmail);
            if (historyData.messages && historyData.messages.length > 0) {
              const formattedHistory = historyData.messages.map((msg: any) => ({
                sender: msg.role === 'user' ? 'user' : 'bot',
                text: msg.text,
                timestamp: new Date(msg.created_at)
              }));
              setChatLog(formattedHistory);
              setShouldShowWelcome(false);
              welcomeShownRef.current = true;
            } else {
              setShouldShowWelcome(true);
            }
          }
        } else {
          setIsEmailRegistered(false);
          setShouldShowWelcome(true);
        }
      } catch (e) {
        console.log("Failed to initialize session", e);
      } finally {
        setTimeout(() => {
          setIsInitializing(false);
        }, 800);
      }
    }
    initSession();
  }, []);

  useEffect(() => {
    try {
      if (typeof window === "undefined") return;

      const savedChat = sessionStorage.getChatLog();
      if (savedChat) {
        setChatLog(
          savedChat.map((msg: any) => ({
            sender: msg.sender,
            text: msg.text,
            timestamp: new Date(msg.timestamp),
          }))
        );
      }

      const savedSessionId = sessionStorage.getSessionId();
      if (savedSessionId !== null) {
        setSessionId(savedSessionId);
      }

      const savedMemory = persistentStorage.getUserMemory();
      if (savedMemory) {
        setUserMemory(savedMemory);
      }

      const savedExpanded = persistentStorage.getIsExpanded();
      if (savedExpanded !== null) {
        setIsExpanded(savedExpanded);
      }

    } catch (e) {
      console.error("Failed to hydrate client state from storage:", e);
    }
  }, []);

  const chatBoxRef = useRef<HTMLDivElement | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const typingIntervalRef = useRef<number | null>(null);
  const botReplyAddedRef = useRef<boolean>(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const welcomeShownRef = useRef<boolean>(false);

  const isScrolledUpRef = useRef<boolean>(false);

  useEffect(() => {
    persistentStorage.setIsExpanded(isExpanded);
    if (window.parent !== window) {
      window.parent.postMessage({
        type: 'PTC_RESIZE',
        payload: {
          width: isExpanded ? window.innerWidth : 400,
          height: isExpanded ? window.innerHeight : 560
        }
      }, '*');
    }
  }, [isExpanded]);

  useEffect(() => {
    sessionStorage.setChatLog(chatLog);
  }, [chatLog]);

  useEffect(() => {
    persistentStorage.setUserMemory(userMemory);
  }, [userMemory]);

  useEffect(() => {
    if (sessionId !== null) {
      sessionStorage.setSessionId(sessionId);
    }
  }, [sessionId]);

  useEffect(() => {
    const chatBox = chatBoxRef.current;
    if (chatBox) {
      const atBottom =
        chatBox.scrollHeight - chatBox.scrollTop - chatBox.clientHeight < 100;
      if (!isScrolledUpRef.current || atBottom) {
        chatBox.scrollTop = chatBox.scrollHeight;
      }
    }
  }, [chatLog, loading, botTypingText]);

  useEffect(() => {
    const chatBox = chatBoxRef.current;
    if (chatBox) {
      const handleScroll = () => {
        const atBottom =
          chatBox.scrollHeight - chatBox.scrollTop - chatBox.clientHeight < 100;
        isScrolledUpRef.current = !atBottom;
      };

      chatBox.addEventListener("scroll", handleScroll);
      return () => {
        chatBox.removeEventListener("scroll", handleScroll);
      };
    }
    return;
  }, []);
  
  const typeEffect = useCallback((fullText: string) => {
    return new Promise<void>((resolve) => {
      const words = fullText.split(" ");
      let wordIndex = 0;
      setBotTypingText("");
      if (typingIntervalRef.current !== null) {
        window.clearInterval(typingIntervalRef.current);
        typingIntervalRef.current = null;
      }
      typingIntervalRef.current = window.setInterval(() => {
        if (
          !abortControllerRef.current ||
          !abortControllerRef.current.signal.aborted
        ) {
          setBotTypingText((prev) => {
            if (wordIndex < words.length) {
              const newText =
                prev + (wordIndex > 0 ? " " : "") + words[wordIndex];
              wordIndex++;
              return newText;
            } else {
              if (typingIntervalRef.current !== null) {
                window.clearInterval(typingIntervalRef.current);
                typingIntervalRef.current = null;
              }
              if (!botReplyAddedRef.current) {
                setChatLog((prevLog) => [
                  ...prevLog,
                  { sender: "bot", text: fullText, timestamp: new Date() },
                ]);
                botReplyAddedRef.current = true;
              }
              resolve();
              return prev;
            }
          });
        } else {
          if (typingIntervalRef.current !== null) {
            window.clearInterval(typingIntervalRef.current);
            typingIntervalRef.current = null;
          }
          resolve();
        }
      }, 100);
    });
  }, []);

  const stopTyping = useCallback(() => {
    if (typingIntervalRef.current !== null) {
      window.clearInterval(typingIntervalRef.current);
      typingIntervalRef.current = null;
    }

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }

    if (botTypingText.trim() !== "" && !botReplyAddedRef.current) {
      setChatLog((prev) => [
        ...prev,
        { sender: "bot", text: botTypingText, timestamp: new Date() },
      ]);
      botReplyAddedRef.current = true;
    }

    setLoading(false);
    setBotTypingText("");
    botReplyAddedRef.current = false;
  }, [botTypingText]);

  useEffect(() => {
    async function showWelcome() {
      // Only show welcome message once when shouldShowWelcome is explicitly set to true
      if (shouldShowWelcome && !isInitializing && !welcomeShownRef.current && chatLog.length === 0) {
        welcomeShownRef.current = true;
        setShouldShowWelcome(false); // Immediately clear to prevent re-triggering
        setLoading(true);
        botReplyAddedRef.current = false;
        
        let welcomeText;
        if (!isEmailRegistered) {
          welcomeText = "Por favor, insira seu e-mail.";
        } else {
          welcomeText = "Olá! 👋 Sou o assistente de saúde da Pain Telehealth, especializado em ajudar pessoas com dor crônica.\n\nPosso te ajudar a entender melhor sua dor, encontrar estratégias de alívio e criar um plano personalizado de autocuidado.\n\nComo posso te ajudar hoje?";
        }
        
        await typeEffect(welcomeText);
        
        setLoading(false);
      }
    }
    showWelcome();
  }, [shouldShowWelcome, isInitializing, typeEffect, chatLog.length, isEmailRegistered]);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event?.target?.files?.[0] ?? null;
    if (file) {
      setSelectedFile(file);
      if (!message.trim()) {
        setMessage("");
      }
    }
  };

  const handleTextareaChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setMessage(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 128)}px`;
    }
  };

  const removeSelectedFile = () => {
    setSelectedFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleEmailSubmit = async () => {
    if (!email.trim() || !email.includes('@')) {
      showNotification('Por favor, insira um endereço de e-mail válido', 'error');
      return;
    }

    setLoading(true);
    try {
      const sessionData = await startSessionByEmail(email.trim());
      
      persistentStorage.setUserEmail(email.trim());
      persistentStorage.setUserId(sessionData.user_id);
      sessionStorage.setSessionId(sessionData.session_id);
      
      setUserId(sessionData.user_id);
      setSessionId(sessionData.session_id);
      setIsEmailRegistered(true);
      
      // Clear the "Por favor, insira seu e-mail" message
      setChatLog([]);
      welcomeShownRef.current = false;
      
      // Check if user has existing chat history
      const historyData = await getHistoryByEmail(email.trim());
      
      if (historyData.messages && historyData.messages.length > 0) {
        // Returning user with history - load history, NO welcome message
        const formattedHistory = historyData.messages.map((msg: any) => ({
          sender: msg.role === 'user' ? 'user' : 'bot',
          text: msg.text,
          timestamp: new Date(msg.created_at)
        }));
        setChatLog(formattedHistory);
        showNotification('Bem-vindo de volta! Histórico de chat carregado.', 'success');
        setShouldShowWelcome(false);
        welcomeShownRef.current = true; // Mark as shown so it won't appear
      } else {
        // Brand new session - SHOW welcome message
        showNotification('Sessão iniciada com sucesso!', 'success');
        setShouldShowWelcome(true);
        // welcomeShownRef will be set by the welcome effect
      }
    } catch (error) {
      console.error('Failed to register email:', error);
      showNotification('Falha ao iniciar a sessão. Por favor, tente novamente.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const sendMessage = useCallback(async (): Promise<void> => {
    if ((!message.trim() && !selectedFile) || loading) return;

    const userMessage = message.trim();
    setChatLog((prev) => [
      ...prev,
      { sender: "user", text: userMessage, timestamp: new Date() },
    ]);
    setMessage("");
    
    // Set loading immediately and ensure it triggers re-render
    setLoading(true);
    setBotTypingText(""); // Explicitly set to empty to show dots
    botReplyAddedRef.current = false;
    abortControllerRef.current = new AbortController();
    const signal = abortControllerRef.current.signal;

    try {
      if (!sessionId) throw new Error("Session not initialized.");
      
      const res = await sendMessageToBackend(sessionId, userMessage);
      const replyText = res.response || "No response from backend.";
      
      if (res.action) {
        // console.log('Action received:', res.action);
      }
      
      if (!signal.aborted) await typeEffect(replyText);
    } catch (err: any) {
      setChatLog((prev) => [
        ...prev,
        { sender: "bot", text: `Error: ${err.message}`, timestamp: new Date() },
      ]);
    } finally {
      setLoading(false);
      setBotTypingText("");
      abortControllerRef.current = null;
    }
  }, [message, loading, sessionId, typeEffect]);

  if (isInitializing) {
    return <LoadingScreen />;
  }

  return (
    <div
      className={`h-screen flex flex-col font-inter transition-all duration-500 ease-in-out cursor-default bg-white text-gray-900 ${
        isExpanded ? 'w-full' : ''
      }`}
    >
      <ChatHeader 
        onClose={() => {
          if (window.parent !== window) {
            window.parent.postMessage({ type: 'PTC_CLOSE' }, '*');
          }
        }}
      />

      {notification && (
        <Notification
          message={notification.message}
          type={notification.type}
          onClose={() => setNotification(null)}
        />
      )}

      <div
        ref={chatBoxRef}
        className={`flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar`}
        aria-live="polite"
        tabIndex={0}
      >
        {chatLog.length === 0 && !loading && (
          <div className="text-center text-gray-400 italic mt-10 sm:mt-20 text-sm sm:text-base">
            Inicie uma conversa com o Pain Telehealth!
            {userMemory.name && (
              <p className="mt-2">Bem-vindo de volta, {userMemory.name}!</p>
            )}
          </div>
        )}
        {chatLog.map((msg, index) => (
          <ChatMessage
            key={index}
            sender={msg.sender}
            text={msg.text}
            timestamp={msg.timestamp}
          />
        ))}

        {loading && <TypingIndicator text={botTypingText} />}
      </div>

      <div className="flex items-center gap-2 px-4 py-3 border-t bg-white border-gray-300 shadow-sm">
        {!isEmailRegistered ? (
          <EmailInput
            email={email}
            loading={loading}
            onChange={setEmail}
            onSubmit={handleEmailSubmit}
          />
        ) : (
          <>
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              style={{ display: "none" }}
              accept="image/*, application/pdf, .txt, audio/*, video/*"
            />

            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={loading}
              aria-label="Attach file"
              className="flex-shrink-0 p-2 rounded-lg transition-all hover:bg-gray-100 text-gray-600 disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/>
              </svg>
            </button>

            <button
              onClick={() => {}}
              disabled={loading}
              aria-label="Emoji picker"
              className="flex-shrink-0 p-2 rounded-lg transition-all hover:bg-gray-100 text-gray-600 disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10"/>
                <path d="M8 14s1.5 2 4 2 4-2 4-2"/>
                <line x1="9" y1="9" x2="9.01" y2="9"/>
                <line x1="15" y1="9" x2="15.01" y2="9"/>
              </svg>
            </button>

            <textarea
              ref={textareaRef}
              value={message}
              placeholder="Digite sua mensagem..."
              onChange={handleTextareaChange}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  if (!loading && (message.trim() || selectedFile)) {
                    void sendMessage();
                    if (textareaRef.current) {
                      textareaRef.current.style.height = 'auto';
                    }
                  }
                }
              }}
              disabled={loading}
              aria-label="Type your message"
              rows={1}
              className="flex-1 px-3 py-2 rounded-lg border-none focus:outline-none focus:ring-0 placeholder-gray-400 text-sm resize-none max-h-32 overflow-y-auto bg-gray-100 text-gray-900 focus:bg-red-200 disabled:opacity-100 disabled:cursor-not-allowed transition-all duration-200"
              style={{ minHeight: '40px' }}
            />

            <button
              onClick={loading ? stopTyping : () => void sendMessage()}
              disabled={(!message.trim() && !selectedFile && !loading)}
              aria-label={loading ? "Stop generating response" : "Send message"}
              className={`flex-shrink-0 p-2 rounded-full transition-all transform active:scale-95 ${
                loading
                  ? "bg-red-500 hover:bg-red-600"
                  : "bg-[#FF2D44] hover:bg-[#FF2D44] text-white"
              } disabled:opacity-40 disabled:cursor-not-allowed text-white`}
            >
              {loading ? (
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="6" y="6" width="12" height="12"/>
                </svg>
              ) : (
                <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
                </svg>
              )}
            </button>
          </>
        )}
      </div>

      {selectedFile && (
        <div className="flex items-center justify-between px-4 py-2 text-xs border-t bg-gray-50 border-gray-200">
          <span className="text-gray-600">
            {selectedFile.type.startsWith("image/") ? "📷 Image" : "📎 File"}:{" "}
            {selectedFile.name}
          </span>
          <button
            onClick={removeSelectedFile}
            className="text-red-500 hover:text-red-600 font-bold"
          >
            ✕
          </button>
        </div>
      )}
    </div>
  );
}
