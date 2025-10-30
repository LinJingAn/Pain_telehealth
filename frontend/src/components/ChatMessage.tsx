import React, { useState } from 'react';

interface QuickReply {
  id: string;
  text: string;
}

interface ChatMessageProps {
  sender: 'user' | 'bot';
  text: string;
  timestamp: Date;
  quickReplies?: QuickReply[];
  onQuickReply?: (text: string) => void;
}

export default function ChatMessage({ sender, text, timestamp, quickReplies, onQuickReply }: ChatMessageProps) {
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
            className="hidden sm:block absolute -top-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity bg-white hover:bg-gray-100 p-1.5 rounded-full shadow-md"
            title={copied ? "Copied!" : "Copy message"}
            aria-label={copied ? "Copied!" : "Copy message"}
          >
            {copied ? (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="green" strokeWidth="2">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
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
      
      {/* Quick Reply Buttons */}
      {sender === "bot" && quickReplies && quickReplies.length > 0 && onQuickReply && (
        <div className="flex flex-wrap gap-2 mt-3">
          {quickReplies.map((reply) => (
            <button
              key={reply.id}
              onClick={() => onQuickReply(reply.text)}
              className="px-4 py-2 rounded-full border-2 border-[#FF2D44] text-[#FF2D44] hover:bg-[#FF2D44] hover:text-white transition-all duration-200 text-sm font-medium shadow-sm hover:shadow-md"
            >
              {reply.text}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

