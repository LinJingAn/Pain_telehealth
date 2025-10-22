import React from 'react';
import Image from 'next/image';

interface ChatHeaderProps {
  onClose: () => void;
}

export default function ChatHeader({ onClose }: ChatHeaderProps) {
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

