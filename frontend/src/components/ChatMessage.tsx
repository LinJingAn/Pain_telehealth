import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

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
          className={`px-4 py-2 sm:px-5 sm:py-3 rounded-2xl break-words shadow-sm ${
            sender === "user"
              ? "text-white"
              : "bg-gray-100 text-gray-800"
          }`}
          style={sender === "user" ? { backgroundColor: '#FF2D44' } : {}}
        >
          {sender === "bot" ? (
            <div className="markdown-content">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({node, ...props}) => <h1 className="text-2xl font-bold mb-3 mt-4 text-gray-900" {...props} />,
                  h2: ({node, ...props}) => <h2 className="text-xl font-bold mb-2 mt-3 text-gray-800" {...props} />,
                  h3: ({node, ...props}) => <h3 className="text-lg font-semibold mb-2 mt-2 text-gray-800" {...props} />,
                  h4: ({node, ...props}) => <h4 className="text-base font-semibold mb-1 mt-2 text-gray-700" {...props} />,
                  p: ({node, ...props}) => <p className="mb-2 leading-relaxed" {...props} />,
                  ul: ({node, ...props}) => <ul className="list-disc ml-4 mb-3 space-y-1" {...props} />,
                  ol: ({node, ...props}) => <ol className="list-decimal ml-4 mb-3 space-y-1" {...props} />,
                  li: ({node, ...props}) => <li className="leading-relaxed ml-1" {...props} />,
                  strong: ({node, ...props}) => <strong className="font-bold text-gray-900" {...props} />,
                  em: ({node, ...props}) => <em className="italic" {...props} />,
                  code: ({node, inline, ...props}: any) => 
                    inline ? (
                      <code className="bg-gray-200 px-1.5 py-0.5 rounded text-sm font-mono" {...props} />
                    ) : (
                      <code className="block bg-gray-200 p-3 rounded-lg text-sm font-mono overflow-x-auto mb-3" {...props} />
                    ),
                  blockquote: ({node, ...props}) => <blockquote className="border-l-4 border-gray-400 pl-4 italic my-3" {...props} />,
                  hr: ({node, ...props}) => <hr className="my-4 border-gray-300" {...props} />,
                  a: ({node, ...props}) => <a className="text-blue-600 hover:underline" {...props} />,
                  table: ({node, ...props}) => <table className="border-collapse border border-gray-300 mb-3" {...props} />,
                  th: ({node, ...props}) => <th className="border border-gray-300 px-3 py-2 bg-gray-200 font-semibold" {...props} />,
                  td: ({node, ...props}) => <td className="border border-gray-300 px-3 py-2" {...props} />,
                }}
              >
                {text}
              </ReactMarkdown>
            </div>
          ) : (
            <span className="whitespace-pre-wrap">{text}</span>
          )}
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

