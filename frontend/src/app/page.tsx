"use client";

import React, { useState, useRef, useEffect, useCallback } from "react";
import type { JSX } from "react";

import { startSession, sendMessageToBackend } from "../lib/api";
import "../styles/chat.css";

type PersonalityKey = "DEFAULT";

interface ChatMessage {
  sender: "user" | "bot";
  text: string;
  timestamp: Date;
}

interface UserMemory {
  [key: string]: any;
}

const AI_PERSONALITIES: Record<
  PersonalityKey,
  { name: string; prompt: string; icon: JSX.Element }
> = {
  DEFAULT: {
    name: " (Default)",
    prompt:
      "You are Pain Telehealth, a helpful and fimriendly AI assistant. Keep your responses concise and informative.",
    icon: <span className="h-4 w-4 mr-1">✨</span>,
  },
};

export default function Home() {
  const [message, setMessage] = useState<string>("");
  const [chatLog, setChatLog] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [botTypingText, setBotTypingText] = useState<string>("");
  const [darkMode, setDarkMode] = useState<boolean>(true);
  const [isAuthReady] = useState<boolean>(true);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [userMemory, setUserMemory] = useState<UserMemory>({});
  const [selectedPersonality, setSelectedPersonality] =
    useState<PersonalityKey>("DEFAULT");
  const [showPersonalityDropdown, setShowPersonalityDropdown] =
    useState<boolean>(false);
  const [sessionId, setSessionId] = useState<number | null>(null);

  useEffect(() => {
    async function initSession() {
      try {
        const res = await startSession(userMemory.name || "User");
        setSessionId(res.session_id);
      } catch (e) {
        console.log("Failed to start chat session", e);
      }
    }
    initSession();
  }, []);

  useEffect(() => {
    try {
      if (typeof window === "undefined") return;

      const savedChat = localStorage.getItem("chatLog");
      if (savedChat) {
        const parsed = JSON.parse(savedChat) as {
          sender: "user" | "bot";
          text: string;
          timestamp: string;
        }[];
        setChatLog(
          parsed.map((msg) => ({
            sender: msg.sender,
            text: msg.text,
            timestamp: new Date(msg.timestamp),
          }))
        );
      }

      const savedDark = localStorage.getItem("darkMode");
      if (savedDark !== null) {
        setDarkMode(JSON.parse(savedDark));
      }

      const savedMemory = localStorage.getItem("userMemory");
      if (savedMemory) {
        setUserMemory(JSON.parse(savedMemory));
      }

      const savedPersonality = localStorage.getItem("selectedPersonality");
      if (savedPersonality) {
        setSelectedPersonality(savedPersonality as PersonalityKey);
      }
    } catch (e) {
      console.error("Failed to hydrate client state from localStorage:", e);
    }
  }, []);

  const creatorName = "Mark Dennis V. Manangan";
  const chatBoxRef = useRef<HTMLDivElement | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const typingIntervalRef = useRef<number | null>(null);
  const botReplyAddedRef = useRef<boolean>(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const isScrolledUpRef = useRef<boolean>(false);

  useEffect(() => {
    localStorage.setItem("darkMode", JSON.stringify(darkMode));
    if (darkMode) {
      document.body.classList.add("dark-mode");
      document.body.classList.remove("light-mode");
    } else {
      document.body.classList.add("light-mode");
      document.body.classList.remove("dark-mode");
    }
  }, [darkMode]);

  // Save chatLog and userMemory to localStorage whenever they change
  useEffect(() => {
    localStorage.setItem("chatLog", JSON.stringify(chatLog));
  }, [chatLog]);

  useEffect(() => {
    localStorage.setItem("userMemory", JSON.stringify(userMemory));
  }, [userMemory]);

  useEffect(() => {
    localStorage.setItem("selectedPersonality", selectedPersonality);
  }, [selectedPersonality]);

  // Modified useEffect for smart scrolling
  useEffect(() => {
    const chatBox = chatBoxRef.current;
    if (chatBox) {
      const atBottom =
        chatBox.scrollHeight - chatBox.scrollTop - chatBox.clientHeight < 100; // 100px tolerance
      if (!isScrolledUpRef.current || atBottom) {
        chatBox.scrollTop = chatBox.scrollHeight;
      }
    }
  }, [chatLog, loading, botTypingText]);

  // useEffect to attach scroll listener
  useEffect(() => {
    const chatBox = chatBoxRef.current;
    if (chatBox) {
      const handleScroll = () => {
        const atBottom =
          chatBox.scrollHeight - chatBox.scrollTop - chatBox.clientHeight < 100; // 100px tolerance
        isScrolledUpRef.current = !atBottom;
      };

      chatBox.addEventListener("scroll", handleScroll);
      return () => {
        chatBox.removeEventListener("scroll", handleScroll);
      };
    }
    return;
  }, []);

  // --- UI/UX Enhancement: Typing Animation logic refined ---
  const typeEffect = useCallback((fullText: string) => {
    return new Promise<void>((resolve) => {
      const words = fullText.split(" "); // Split the text into words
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
              // Append the next word, plus a space if it's not the first word
              const newText =
                prev + (wordIndex > 0 ? " " : "") + words[wordIndex];
              wordIndex++;
              return newText;
            } else {
              // All words typed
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
              return prev; // Return existing text as typing is complete
            }
          });
        } else {
          if (typingIntervalRef.current !== null) {
            window.clearInterval(typingIntervalRef.current);
            typingIntervalRef.current = null;
          }
          resolve();
        }
      }, 70); // Adjusted speed to 70ms per word for readable animation.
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

    // Ensure any partially typed message is added to chatLog
    if (botTypingText.trim() !== "" && !botReplyAddedRef.current) {
      setChatLog((prev) => [
        ...prev,
        { sender: "bot", text: botTypingText, timestamp: new Date() },
      ]);
      botReplyAddedRef.current = true;
    }

    setLoading(false);
    setBotTypingText("");
    botReplyAddedRef.current = false; // Reset for next message
  }, [botTypingText]);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event?.target?.files?.[0] ?? null;
    if (file) {
      setSelectedFile(file);
      // Optional: Clear message input if a file is selected only if it's not already typed
      if (!message.trim()) {
        setMessage("");
      }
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

  return (
    <div
      className={`h-screen flex flex-col items-center p-4 pb-0 relative font-inter transition-all duration-500 ease-in-out cursor-default
        ${
          darkMode
            ? "bg-gradient-to-br from-gray-900 to-black text-gray-100"
            : "bg-gradient-to-br from-blue-100 to-purple-200 text-gray-900"
        }`}
    >
      <div className="absolute top-4 right-4 flex gap-2 z-10">
        <button
          onClick={() => {
            if (window.parent !== window) {
              window.parent.postMessage({ type: 'PTC_CLOSE' }, '*');
            }
          }}
          aria-label="Close chat"
          className="p-2 rounded-full bg-red-500/80 backdrop-blur-md hover:bg-red-600 transition-all duration-300 transform hover:scale-105 cursor-pointer shadow-lg"
          title="Close chat"
        >
          <span className="h-6 w-6 text-white">✕</span>
        </button>
        <button
          onClick={() => setDarkMode((prev) => !prev)}
          aria-label="Toggle dark mode"
          className="p-2 rounded-full bg-white/10 backdrop-blur-md hover:bg-white/20 transition-all duration-300 transform hover:scale-105 cursor-pointer shadow-lg"
        >
          {darkMode ? (
            <span className="h-6 w-6 text-yellow-300">☀️</span>
          ) : (
            <span className="h-6 w-6 text-indigo-800">🌙</span>
          )}
        </button>
      </div>

      <h1 className="text-4xl sm:text-5xl font-extrabold mb-4 sm:mb-8 drop-shadow-lg select-none text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-400 animate-pulse-light text-center">
        PAIN TELEHEALTH AI
      </h1>

      <div
        ref={chatBoxRef}
        className={`w-full max-w-3xl flex-1 overflow-y-auto rounded-3xl shadow-inset-lg p-4 sm:p-6 mb-4 sm:mb-6 scrollbar-hide
          ${darkMode ? "bg-gray-800/60" : "bg-white/70"}
          backdrop-blur-xl space-y-4 sm:space-y-5 border border-transparent
          ${
            darkMode
              ? "border-t-purple-700/50 border-l-blue-700/50"
              : "border-t-blue-300/50 border-l-purple-300/50"
          }
          transition-all duration-500 ease-in-out`}
        aria-live="polite"
        tabIndex={0}
      >
        {chatLog.length === 0 && !loading && (
          <div className="text-center text-gray-400 italic mt-10 sm:mt-20 text-sm sm:text-base">
            Start a conversation with Pain Telehealth!
            {userMemory.name && (
              <p className="mt-2">Welcome back, {userMemory.name}!</p>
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
            <span
              className={`text-xs font-medium mb-1 opacity-70 flex items-center ${
                msg.sender === "user"
                  ? darkMode
                    ? "text-blue-300"
                    : "text-blue-600"
                  : darkMode
                  ? "text-purple-300"
                  : "text-purple-600"
              }`}
            >
              {msg.sender === "user" ? (
                <span className="h-3 w-3 mr-1">👤</span>
              ) : (
                AI_PERSONALITIES[selectedPersonality].icon
              )}
              {msg.sender === "user"
                ? userMemory.name || "You"
                : "Pain Telehealth"}
              <span className="ml-2 text-xs opacity-50">
                {new Date(msg.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </span>
            </span>
            <div
              className={`px-4 py-2 sm:px-5 sm:py-3 rounded-2xl break-words whitespace-pre-wrap shadow-md transform transition-all duration-300 ease-out-back ${
                msg.sender === "user"
                  ? "bg-blue-600 text-white"
                  : darkMode
                  ? "bg-gray-700 text-gray-50"
                  : "bg-gray-200 text-gray-800"
              }`}
            >
              {msg.text}
            </div>
          </div>
        ))}

        {loading && botTypingText && (
          <div className="flex flex-col max-w-[90%] sm:max-w-[75%] mr-auto items-start text-sm sm:text-base">
            <span
              className={`text-xs font-medium mb-1 opacity-70 flex items-center ${
                darkMode ? "text-purple-300" : "text-purple-600"
              }`}
            >
              {AI_PERSONALITIES[selectedPersonality].icon}Pain Telehealth
            </span>
            <div
              className={`px-4 py-2 sm:px-5 sm:py-3 rounded-2xl italic break-words whitespace-pre-wrap shadow-md ${
                darkMode
                  ? "bg-gray-700 text-gray-50"
                  : "bg-gray-200 text-gray-800"
              }`}
            >
              {botTypingText}
              <span className="blinking-cursor text-purple-400">|</span>
            </div>
          </div>
        )}

        {loading && !botTypingText && (
          <div className="flex items-center justify-start text-purple-400 text-xs sm:text-sm animate-pulse ml-2">
            <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce-dot animation-delay-0"></div>
            <div className="w-2 h-2 bg-purple-400 rounded-full ml-1 animate-bounce-dot animation-delay-100"></div>
            <div className="w-2 h-2 bg-purple-400 rounded-full ml-1 animate-bounce-dot animation-delay-200"></div>
            <span className="ml-2">Thinking...</span>
          </div>
        )}
      </div>

      <div
        className={`w-full max-w-3xl flex items-center gap-2 sm:gap-3 p-2 rounded-xl shadow-xl backdrop-blur-lg
        ${
          darkMode
            ? "bg-gray-800/70 border border-purple-700/50"
            : "bg-white/80 border border-blue-300/50"
        }
        transition-all duration-500 ease-in-out mb-4`}
      >
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileChange}
          style={{ display: "none" }}
          accept="image/*, application/pdf, .txt, audio/*, video/*"
        />

        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={loading || !isAuthReady}
          aria-label="Attach file"
          className={`flex-shrink-0 w-10 h-10 sm:w-12 sm:h-12 rounded-full flex items-center justify-center transition-all duration-300 transform active:scale-95 shadow-lg
            ${
              darkMode
                ? "bg-gray-700 text-gray-300 hover:bg-gray-600"
                : "bg-gray-200 text-gray-700 hover:bg-gray-300"
            }
            disabled:opacity-40 disabled:cursor-not-allowed`}
        >
          <span className="h-5 w-5 sm:h-6 sm:w-6">＋</span>
        </button>

        <input
          type="text"
          value={message}
          placeholder={"Type your message to Pain Telehealth..."}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              if (!loading && (message.trim() || selectedFile)) {
                void sendMessage();
              }
            }
          }}
          disabled={loading || !isAuthReady}
          aria-label="Type your message"
          className={`flex-1 px-3 py-2 sm:px-5 sm:py-3 rounded-xl border-none focus:outline-none focus:ring-0 placeholder-gray-400 text-sm sm:text-base
            ${
              darkMode
                ? "bg-gray-700/50 text-gray-100 caret-purple-400 focus:bg-gray-700"
                : "bg-white/70 text-gray-900 caret-blue-600 focus:bg-white"
            }
            disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-300`}
        />
        <button
          onClick={loading ? stopTyping : () => void sendMessage()}
          disabled={
            (!message.trim() && !selectedFile && !loading) || !isAuthReady
          }
          aria-label={loading ? "Stop generating response" : "Send message"}
          className={`flex-shrink-0 px-4 py-2 sm:px-6 sm:py-3 rounded-xl transition-all duration-300 transform active:scale-95 shadow-lg text-sm sm:text-base
            ${
              loading
                ? darkMode
                  ? "bg-red-600 text-white hover:bg-red-500 animate-pulse"
                  : "bg-red-500 text-white hover:bg-red-400"
                : darkMode
                ? "bg-gradient-to-r from-purple-600 to-indigo-600 text-white hover:from-purple-500 hover:to-indigo-500"
                : "bg-gradient-to-r from-blue-500 to-purple-500 text-white hover:from-blue-400 hover:to-purple-400"
            }
            disabled:opacity-40 disabled:cursor-not-allowed`}
        >
          {loading ? (
            <span className="h-5 w-5 inline-block sm:mr-1">⏹</span>
          ) : (
            <span className="h-5 w-5 inline-block sm:mr-1">✈️</span>
          )}
          <span className="hidden sm:inline">{loading ? "Stop" : "Send"}</span>
        </button>
      </div>
      {selectedFile && (
        <div
          className={`flex items-center justify-center space-x-2 p-2 rounded-lg text-xs sm:text-sm mt-2 mb-4
            ${
              darkMode
                ? "bg-gray-700 text-gray-200"
                : "bg-gray-200 text-gray-700"
            }`}
        >
          <span>
            {selectedFile.type.startsWith("image/") ? "Image" : "File"}:{" "}
            {selectedFile.name}
          </span>
          <button
            onClick={removeSelectedFile}
            className="text-red-500 hover:text-red-700"
          >
            &times;
          </button>
        </div>
      )}
    </div>
  );
}
