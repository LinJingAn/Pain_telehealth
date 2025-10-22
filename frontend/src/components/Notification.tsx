import React from 'react';

interface NotificationProps {
  message: string;
  type: 'success' | 'error' | 'info';
  onClose: () => void;
}

export default function Notification({ message, type, onClose }: NotificationProps) {
  const getIcon = () => {
    switch (type) {
      case 'success':
        return (
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M5 13l4 4L19 7" />
          </svg>
        );
      case 'error':
        return (
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M6 18L18 6M6 6l12 12" />
          </svg>
        );
      case 'info':
      default:
        return (
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        );
    }
  };

  const getStyles = () => {
    switch (type) {
      case 'success':
        return 'bg-green-500/95 border-green-400/30 text-white';
      case 'error':
        return 'bg-red-500/95 border-red-400/30 text-white';
      case 'info':
      default:
        return 'bg-blue-500/95 border-blue-400/30 text-white';
    }
  };

  return (
    <div
      className="absolute top-0 left-1/2 transform -translate-x-1/2 z-50 animate-slide-down-from-top px-4 pt-4"
      style={{
        animation: 'slideDownFromTop 0.5s cubic-bezier(0.16, 1, 0.3, 1)',
        maxWidth: 'calc(100% - 32px)'
      }}
    >
      <div
        className={`backdrop-blur-md rounded-xl shadow-lg flex items-center gap-2.5 px-3.5 py-2.5 min-w-[280px] border ${getStyles()}`}
        style={{
          boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)'
        }}
      >
        <div className="flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center bg-white/20">
          {getIcon()}
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-xs font-semibold leading-tight">{message}</p>
        </div>
        <button
          onClick={onClose}
          className="flex-shrink-0 p-0.5 rounded-lg hover:bg-white/20 transition-all duration-200"
          aria-label="Fechar notificação"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>
    </div>
  );
}

