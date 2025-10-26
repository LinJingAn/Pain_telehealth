import React, { useState } from 'react';

interface ChatMessageProps {
  sender: 'user' | 'bot';
  text: string;
  timestamp: Date;
}

export default function ChatMessage({ sender, text, timestamp }: ChatMessageProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  return (
    <div
      className={`flex flex-col max-w-[90%] sm:max-w-[75%] text-sm sm:text-base ${
        sender === "user"
          ? "ml-auto items-end"
          : "mr-auto items-start"
      }`}
    >
      <div className="relative group">
        <div
          className={`px-4 py-2 sm:px-5 sm:py-3 rounded-2xl break-words whitespace-pre-wrap shadow-sm ${
            sender === "user"
              ? "text-white"
              : "bg-gray-100 text-gray-800"
          }`}
          style={sender === "user" ? { backgroundColor: '#FF2D44' } : {}}
        >
          {text}
        </div>
        {sender === "bot" && (
          <button
            onClick={handleCopy}
            className="absolute -top-2 -right-2 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity bg-white hover:bg-gray-100 p-2 rounded-full shadow-md active:scale-95 touch-manipulation"
            title={copied ? "Copied!" : "Copy message"}
            aria-label={copied ? "Copied!" : "Copy message"}
          >
            {copied ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="green" strokeWidth="2" className="sm:w-4 sm:h-4">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="sm:w-4 sm:h-4">
                <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
              </svg>
            )}
          </button>
        )}
      </div>
      <span className="text-xs opacity-50 mt-1 text-gray-500">
        {new Date(timestamp).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        })}
      </span>
    </div>
  );
}

