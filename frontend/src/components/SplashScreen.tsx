import { useEffect, useState } from "react";

interface SplashScreenProps {
  onComplete: () => void;
}

export function SplashScreen({ onComplete }: SplashScreenProps) {
  const [exiting, setExiting] = useState(false);

  useEffect(() => {
    const exitTimer = window.setTimeout(() => setExiting(true), 1350);
    const doneTimer = window.setTimeout(() => onComplete(), 1850);
    return () => {
      window.clearTimeout(exitTimer);
      window.clearTimeout(doneTimer);
    };
  }, [onComplete]);

  return (
    <div
      role="status"
      aria-label="Loading application"
      onClick={() => {
        setExiting(true);
        window.setTimeout(onComplete, 250);
      }}
      className={`fixed inset-0 z-50 flex flex-col items-center justify-between bg-white px-6 py-12 transition-all duration-500 ease-out select-none ${
        exiting ? "scale-110 opacity-0 pointer-events-none" : "scale-100 opacity-100"
      }`}
    >
      <div />

      <div className="flex flex-col items-center gap-3 animate-splash-zoom-in">
        <img
          src="/logo.jpg"
          alt="TrendNew logo"
          className="h-52 w-52 object-contain"
        />
        <p className="text-sm font-medium tracking-wide text-[#0b1b3a]/70">
          Global AI Market Intelligence
        </p>
      </div>

      <div className="flex items-center gap-2 pb-4" aria-hidden="true">
        <span
          className="h-2 w-2 rounded-full bg-[#0b1b3a] animate-splash-dot"
          style={{ animationDelay: "0ms" }}
        />
        <span
          className="h-2 w-2 rounded-full bg-[#0b1b3a] animate-splash-dot"
          style={{ animationDelay: "200ms" }}
        />
        <span
          className="h-2 w-2 rounded-full bg-[#0b1b3a] animate-splash-dot"
          style={{ animationDelay: "400ms" }}
        />
      </div>
    </div>
  );
}
