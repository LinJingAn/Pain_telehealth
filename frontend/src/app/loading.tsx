import React from "react";
import Image from "next/image";

export default function Loading() {
  return (
    <div className="h-screen w-full flex flex-col items-center justify-center bg-white">
      <div className="flex flex-col items-center gap-6">
        {/* Logo with spinning circle */}
        <div className="relative">
          <div className="absolute inset-0 rounded-full border-4 border-transparent border-t-[#FF2D44] border-r-[#FF2D44] animate-spin" style={{ width: '112px', height: '112px' }}></div>
          <div className="bg-white rounded-full p-4 shadow-lg relative z-10">
            <Image 
              src="/images/logo.png" 
              alt="Pain Telehealth" 
              width={80} 
              height={80}
              priority
            />
          </div>
        </div>
        
        <h1 className="text-2xl font-semibold text-gray-800">Pain Telehealth</h1>
        <p className="text-gray-500 text-sm">Loading your telehealth assistant...</p>
      </div>
    </div>
  );
}

