"use client";

import React, { useState, useRef, useEffect, useCallback } from "react";
import Image from "next/image";

import { startSession, sendMessageToBackend } from "../lib/api";
import { persistentStorage, sessionStorage } from "../lib/storage";
import "../styles/chat.css";

interface ChatMessage {
  sender: "user" | "bot";
  text: string;
  timestamp: Date;
}

interface UserMemory {
  [key: string]: any;
}

export default function Home() {
  const [message, setMessage] = useState<string>("");
  const [chatLog, setChatLog] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [botTypingText, setBotTypingText] = useState<string>("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [userMemory, setUserMemory] = useState<UserMemory>({});
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [isExpanded, setIsExpanded] = useState<boolean>(false);
  const [isInitializing, setIsInitializing] = useState<boolean>(true);

  const [shouldShowWelcome, setShouldShowWelcome] = useState<boolean>(false);

  useEffect(() => {
    async function initSession() {
      try {
        const savedChat = sessionStorage.getChatLog();
        const savedSessionId = sessionStorage.getSessionId();
        
        if (savedSessionId !== null && savedChat && savedChat.length > 0) {
          setSessionId(savedSessionId);
          setShouldShowWelcome(false);
        } else {
          const res = await startSession(userMemory.name || "User");
          setSessionId(res.session_id);
          setShouldShowWelcome(true);
        }
      } catch (e) {
        console.log("Failed to start chat session", e);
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
      if (shouldShowWelcome && !isInitializing) {
        setLoading(true);
        botReplyAddedRef.current = false;
        
        const welcomeText = "Olá! Estou aqui para ajudar com questões sobre dor crônica e fornecer orientações gerais. Sobre o que você gostaria de saber?";
        await typeEffect(welcomeText);
        
        setLoading(false);
        setShouldShowWelcome(false);
      }
    }
    showWelcome();
  }, [shouldShowWelcome, isInitializing, typeEffect]);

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

  const sendMessage = useCallback(async (): Promise<void> => {
    if ((!message.trim() && !selectedFile) || loading) return;

    setChatLog((prev) => [
      ...prev,
      { sender: "user", text: message.trim(), timestamp: new Date() },
    ]);
    setLoading(true);
    setMessage("");
    botReplyAddedRef.current = false;
    abortControllerRef.current = new AbortController();
    const signal = abortControllerRef.current.signal;

    try {
      if (!sessionId) throw new Error("Session not initialized.");
      const res = await sendMessageToBackend(sessionId, message.trim());
      const replyText = res.assistant || "No response from backend.";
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
    return (
      <div className="h-screen w-full flex flex-col items-center justify-center bg-white">
        <div className="flex flex-col items-center gap-6">
          <div className="relative">
            <div className="absolute inset-0 rounded-full border-4 border-transparent border-t-[#FF2D44] border-r-[#FF2D44] animate-spin" style={{ width: '112px', height: '112px' }}></div>
            <div className="bg-white rounded-full p-4 shadow-lg relative z-10">
              <Image 
                src="/images/logo.png" 
                alt="Pain Telehealth" 
                width={80} 
                height={80}
                priority
              />
            </div>
          </div>
          
          <h1 className="text-2xl font-semibold text-gray-800">Pain Telehealth</h1>
          <p className="text-gray-500 text-sm">Carregando seu assistente de telesaúde...</p>
        </div>
      </div>
    );
  }

  return (
    <div
      className={`h-screen flex flex-col font-inter transition-all duration-500 ease-in-out cursor-default bg-white text-gray-900 ${
        isExpanded ? 'w-full' : ''
      }`}
    >
      <div className="flex items-center justify-between px-4 py-3 border-b bg-[#FF2D44] border-gray-300 shadow-sm">

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="bg-white rounded-full p-1">
              <Image src="/images/logo.png" alt="Pain Telehealth" width={40} height={40} />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-white">Pain Telehealth</h1>
              <p className="text-xs text-white">A equipe também pode ajudar</p>
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => {
              if (window.parent !== window) {
                window.parent.postMessage({ type: 'PTC_CLOSE' }, '*');
              }
            }}
            aria-label="Close chat"
            className="p-2 rounded-lg transition-all hover:bg-red-600 text-white"
            title="Close chat"
          >
            <span className="text-xl">✕</span>
          </button>
        </div>
      </div>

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
          <div
            key={index}
            className={`flex flex-col max-w-[90%] sm:max-w-[75%] text-sm sm:text-base ${
              msg.sender === "user"
                ? "ml-auto items-end"
                : "mr-auto items-start"
            }`}
          >
            <div
              className={`px-4 py-2 sm:px-5 sm:py-3 rounded-2xl break-words whitespace-pre-wrap shadow-sm ${
                msg.sender === "user"
                  ? "text-white"
                  : "bg-gray-100 text-gray-800"
              }`}
              style={msg.sender === "user" ? { backgroundColor: '#FF2D44' } : {}}
            >
              {msg.text}
            </div>
            <span className="text-xs opacity-50 mt-1 text-gray-500">
              {new Date(msg.timestamp).toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
          </div>
        ))}

        {loading && botTypingText && (
          <div className="flex flex-col max-w-[90%] sm:max-w-[75%] mr-auto items-start text-sm sm:text-base">
            <div className="px-4 py-2 sm:px-5 sm:py-3 rounded-2xl italic break-words whitespace-pre-wrap shadow-sm bg-gray-100 text-gray-800">
              {botTypingText}
              <span className="blinking-cursor text-[#FF2D44]">|</span>
            </div>
          </div>
        )}

        {loading && !botTypingText && (
          <div className="flex items-center justify-start text-[#FF2D44] text-xs sm:text-sm animate-pulse ml-2">
            <div className="w-2 h-2 bg-[#FF2D44] rounded-full animate-bounce-dot animation-delay-0"></div>
            <div className="w-2 h-2 bg-[#FF2D44] rounded-full ml-1 animate-bounce-dot animation-delay-100"></div>
            <div className="w-2 h-2 bg-[#FF2D44] rounded-full ml-1 animate-bounce-dot animation-delay-200"></div>
            <span className="ml-2">Pensando...</span>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 px-4 py-3 border-t bg-white border-gray-300 shadow-sm">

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
