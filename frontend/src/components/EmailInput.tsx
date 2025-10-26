import React from "react";

interface EmailInputProps {
  email: string;
  loading: boolean;
  onChange: (email: string) => void;
  onSubmit: () => void;
}

export default function EmailInput({
  email,
  loading,
  onChange,
  onSubmit,
}: EmailInputProps) {
  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !loading) {
      onSubmit();
    }
  };

  return (
    <div className="flex gap-2 w-full">
      <input
        type="email"
        value={email}
        onChange={(e) => onChange(e.target.value)}
        onKeyPress={handleKeyPress}
        placeholder="email@example.com"
        disabled={loading}
        className="flex-1 px-3 py-2 rounded-lg border-2 border-[#FF2D44] focus:outline-none focus:ring-2 focus:ring-[#FF2D44] placeholder-gray-400 text-sm"
      />
      <button
        onClick={onSubmit}
        disabled={loading || !email.trim()}
        className="px-6 py-2 rounded-lg font-semibold text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed"
        style={{ backgroundColor: email.trim() ? "#FF2D44" : "#ccc" }}
      >
        Start
      </button>
    </div>
  );
}
