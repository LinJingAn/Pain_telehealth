import React from 'react';

interface ChatMessageProps {
  sender: 'user' | 'bot';
  text: string;
  timestamp: Date;
}

export default function ChatMessage({ sender, text, timestamp }: ChatMessageProps) {
  return (
    <div
      className={`flex flex-col max-w-[90%] sm:max-w-[75%] text-sm sm:text-base ${
        sender === "user"
          ? "ml-auto items-end"
          : "mr-auto items-start"
      }`}
    >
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
      <span className="text-xs opacity-50 mt-1 text-gray-500">
        {new Date(timestamp).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        })}
      </span>
    </div>
  );
}

