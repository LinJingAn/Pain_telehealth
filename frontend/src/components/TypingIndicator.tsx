import React from 'react';

interface TypingIndicatorProps {
  text?: string;
}

export default function TypingIndicator({ text }: TypingIndicatorProps) {
  if (text) {
    return (
      <div className="flex flex-col max-w-[90%] sm:max-w-[75%] mr-auto items-start text-sm sm:text-base">
        <div className="px-4 py-2 sm:px-5 sm:py-3 rounded-2xl italic break-words whitespace-pre-wrap shadow-sm bg-gray-100 text-gray-800">
          {text}
          <span className="blinking-cursor text-[#FF2D44]">|</span>
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-start text-[#FF2D44] text-xs sm:text-sm animate-pulse ml-2">
      <div className="w-2 h-2 bg-[#FF2D44] rounded-full animate-bounce-dot animation-delay-0"></div>
      <div className="w-2 h-2 bg-[#FF2D44] rounded-full ml-1 animate-bounce-dot animation-delay-100"></div>
      <div className="w-2 h-2 bg-[#FF2D44] rounded-full ml-1 animate-bounce-dot animation-delay-200"></div>
      <span className="ml-2">Pensando...</span>
    </div>
  );
}

