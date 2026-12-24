import React, { useEffect, useRef } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight } from "lucide-react";

interface BoatIntroOverlayProps {
  visible: boolean;
  onComplete: () => void;
}

export const BoatIntroOverlay: React.FC<BoatIntroOverlayProps> = ({ visible, onComplete }) => {
  const onCompleteRef = useRef(onComplete);
  onCompleteRef.current = onComplete;

  useEffect(() => {
    if (!visible) return;
    const reduced =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const durationMs = reduced ? 5500 : 7500;
    const timer = window.setTimeout(() => {
      onCompleteRef.current();
    }, durationMs);
    return () => window.clearTimeout(timer);
  }, [visible]);

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          className="boat-intro-overlay"
          role="dialog"
          aria-label="ARGO AI System Ocean Opening Experience"
          initial={{ opacity: 1 }}
          exit={{ opacity: 0, transition: { duration: 0.75, ease: [0.22, 1, 0.36, 1] } }}
        >
          <div className="intro-sun-glow" aria-hidden="true" />

          {/* Soft drifting clouds */}
          <motion.div
            className="intro-cloud intro-cloud-1"
            aria-hidden="true"
            animate={{ x: [0, 28, 0] }}
            transition={{ duration: 7, repeat: Infinity, ease: "easeInOut" }}
          />
          <motion.div
            className="intro-cloud intro-cloud-2"
            aria-hidden="true"
            animate={{ x: [0, -24, 0] }}
            transition={{ duration: 9, repeat: Infinity, ease: "easeInOut" }}
          />

          {/* Centered brand title */}
          <motion.div
            className="intro-brand-center"
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="intro-pill">Indian Ocean Intelligence</span>
            <h1>ARGO AI SYSTEM</h1>
            <p>Charting Autonomous Ocean Telemetry &amp; Predictive CTD Science</p>
          </motion.div>

          {/* Animated floating research sailboat */}
          <motion.div
            className="intro-boat-track"
            aria-hidden="true"
            initial={{ x: "-34vw", opacity: 0 }}
            animate={{ x: "26vw", opacity: 1 }}
            transition={{ duration: 7.2, ease: "easeInOut" }}
          >
            <motion.svg
              width="124"
              height="96"
              viewBox="0 0 124 96"
              fill="none"
              animate={{ y: [0, -6, 0, -4, 0], rotate: [-1.4, 1.6, -1.2] }}
              transition={{ duration: 2.6, repeat: Infinity, ease: "easeInOut" }}
            >
              {/* Hull */}
              <path
                d="M18 64 L106 64 L92 80 C88 84 82 86 76 86 L40 86 C33 86 27 83 23 77 Z"
                fill="#ffffff"
                stroke="#0284c7"
                strokeWidth="2.5"
              />
              <path d="M24 68 L98 68" stroke="#38bdf8" strokeWidth="2.5" strokeLinecap="round" />
              {/* Cabin & mast */}
              <rect x="48" y="54" width="24" height="10" rx="4" fill="#e0f2fe" stroke="#0284c7" strokeWidth="2" />
              <line x1="60" y1="14" x2="60" y2="54" stroke="#0369a1" strokeWidth="2.6" strokeLinecap="round" />
              {/* Main sail */}
              <path
                d="M62 17 L96 58 L62 58 Z"
                fill="#ffffff"
                stroke="#0284c7"
                strokeWidth="2"
                strokeLinejoin="round"
              />
              {/* Fore sail */}
              <path
                d="M58 22 L32 58 L58 58 Z"
                fill="#e0f2fe"
                stroke="#0284c7"
                strokeWidth="2"
                strokeLinejoin="round"
              />
              {/* Pennant */}
              <path d="M60 14 L74 17 L60 21 Z" fill="#0ea5e9" />
            </motion.svg>
          </motion.div>

          {/* Layered sky-blue ocean waves */}
          <svg
            className="intro-wave intro-wave-back"
            viewBox="0 0 1440 220"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path
              d="M0 110 Q 180 65, 360 110 T 720 110 T 1080 110 T 1440 110 L 1440 220 L 0 220 Z"
              fill="#7dd3fc"
              fillOpacity="0.45"
            />
          </svg>
          <svg
            className="intro-wave intro-wave-mid"
            viewBox="0 0 1440 220"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path
              d="M0 128 Q 240 82, 480 128 T 960 128 T 1440 128 L 1440 220 L 0 220 Z"
              fill="#38bdf8"
              fillOpacity="0.6"
            />
          </svg>
          <svg
            className="intro-wave intro-wave-front"
            viewBox="0 0 1440 220"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path
              d="M0 148 Q 180 112, 360 148 T 720 148 T 1080 148 T 1440 148 L 1440 220 L 0 220 Z"
              fill="#0284c7"
              fillOpacity="0.82"
            />
          </svg>

          <button type="button" className="intro-skip-btn" onClick={onComplete}>
            <span>Enter Observatory</span>
            <ArrowRight size={15} />
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
};
