import React, { useRef, useEffect } from "react";

interface OTPInputProps {
  email: string;
  otp: string;
  loading: boolean;
  onChange: (otp: string) => void;
  onSubmit: () => void;
  onResend?: () => void;
}

const OTPInput = ({
  email,
  otp,
  loading,
  onChange,
  onSubmit,
  onResend,
}: OTPInputProps) => {
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  useEffect(() => {
    // Focus first input on mount
    if (inputRefs.current[0]) {
      inputRefs.current[0].focus();
    }
  }, []);

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>, index: number) => {
    if (e.key === "Enter" && !loading && otp.length === 6) {
      onSubmit();
    }
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pastedData = e.clipboardData.getData("text").trim();
    
    // Only accept numeric OTP codes
    const numericCode = pastedData.replace(/[^0-9]/g, "");
    
    if (numericCode.length === 6) {
      onChange(numericCode);
      // Focus on the last input
      if (inputRefs.current[5]) {
        inputRefs.current[5].focus();
      }
    } else if (numericCode.length > 6) {
      // If more than 6 digits, take only the first 6
      onChange(numericCode.substring(0, 6));
      if (inputRefs.current[5]) {
        inputRefs.current[5].focus();
      }
    }
  };

  return (
    <div className="w-full flex flex-col items-center gap-4">
      <div className="text-sm text-gray-600 text-center">
        Código enviado para: <span className="font-semibold">{email}</span>
      </div>
      
      <div className="flex gap-2 justify-center">
        {Array(6)
          .fill("")
          .map((_, index) => (
            <input
              key={index}
              ref={(el) => {
                inputRefs.current[index] = el;
              }}
              type="text"
              inputMode="numeric"
              maxLength={1}
              value={otp[index] || ""}
              onChange={(e) => {
                const value = e.target.value.replace(/[^0-9]/g, "");
                if (value) {
                  const newOtp = otp.split("");
                  newOtp[index] = value;
                  onChange(newOtp.join("").substring(0, 6));
                  
                  // Auto-focus next input
                  if (index < 5 && inputRefs.current[index + 1]) {
                    inputRefs.current[index + 1]?.focus();
                  }
                }
              }}
              onKeyDown={(e: React.KeyboardEvent<HTMLInputElement>) => {
                if (e.key === "Backspace") {
                  // If current field has a value, clear it
                  if (otp[index]) {
                    const newOtp = otp.split("");
                    newOtp[index] = "";
                    onChange(newOtp.join(""));
                  } 
                  // If current field is empty and we have a previous field, go to it
                  else if (index > 0 && inputRefs.current[index - 1]) {
                    inputRefs.current[index - 1]?.focus();
                  }
                }
              }}
              onKeyPress={(e) => handleKeyPress(e, index)}
              onPaste={index === 0 ? handlePaste : undefined}
              disabled={loading}
              className="w-12 h-14 text-center text-xl font-semibold border-2 border-[#FF2D44] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#FF2D44] focus:border-[#FF2D44] transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            />
          ))}
      </div>
      
      <div className="flex flex-col gap-2 items-center w-full">
        <button
          onClick={onSubmit}
          disabled={loading || otp.length !== 6}
          className={`w-full px-8 py-2 rounded-lg font-semibold text-white transition-all ${
            loading || otp.length !== 6
              ? "bg-gray-300 cursor-not-allowed"
              : "bg-[#FF2D44] hover:bg-[#E02040]"
          } disabled:opacity-40 disabled:cursor-not-allowed`}
        >
          {loading ? "Verificando..." : "Verificar"}
        </button>
        
        {onResend && (
          <button
            onClick={onResend}
            disabled={loading}
            className="text-sm text-[#FF2D44] hover:text-[#E02040] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            Reenviar código
          </button>
        )}
      </div>
    </div>
  );
};

export default OTPInput;
