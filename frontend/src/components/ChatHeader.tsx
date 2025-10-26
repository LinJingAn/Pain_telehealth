import React from 'react';
import Image from 'next/image';

interface ChatHeaderProps {
  onClose: () => void;
  onDeleteSession?: () => void;
}

export default function ChatHeader({ onClose, onDeleteSession }: ChatHeaderProps) {
  return (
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
        {onDeleteSession && (
          <button
            onClick={onDeleteSession}
            aria-label="Delete session"
            className="p-2 rounded-lg transition-all hover:bg-red-700 text-white"
            title="Delete session"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="3 6 5 6 21 6"></polyline>
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
            </svg>
          </button>
        )}
        <button
          onClick={onClose}
          aria-label="Close chat"
          className="p-2 rounded-lg transition-all hover:bg-red-600 text-white"
          title="Close chat"
        >
          <span className="text-xl">✕</span>
        </button>
      </div>
    </div>
  );
}

