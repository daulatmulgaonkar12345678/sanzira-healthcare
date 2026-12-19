/**
 * The Sanzira mark: lotus petals + healthcare heartbeat, navy and emerald.
 *
 * PLACEHOLDER: this is a hand-built vector in place of the supplied logo file.
 * Replace `public/logo.svg` and `app/icon.svg` with the official artwork when it
 * is available; nothing else in the code needs to change.
 */
export function Logo({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 48 48"
      role="img"
      aria-label="Sanzira Healthcare lotus and heartbeat mark"
      className={className}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="24" cy="24" r="23" stroke="#0A1F33" strokeWidth="1.5" />
      {/* lotus petals */}
      <path d="M24 30c-4.2-2.6-6.6-6.1-6.6-9.6 0-2.2 1-3.9 2.2-4.9 1.4 1.5 2.6 3.6 3.2 6" stroke="#0A1F33" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M24 30c4.2-2.6 6.6-6.1 6.6-9.6 0-2.2-1-3.9-2.2-4.9-1.4 1.5-2.6 3.6-3.2 6" stroke="#0A1F33" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M24 31.4c-2.6-1.4-4.3-3.2-5.2-5.2M24 31.4c2.6-1.4 4.3-3.2 5.2-5.2" stroke="#0A1F33" strokeWidth="1.4" strokeLinecap="round" />
      {/* petals base */}
      <path d="M15.5 30.4c2.6 1.9 5.5 2.9 8.5 2.9s5.9-1 8.5-2.9" stroke="#0A1F33" strokeWidth="1.6" strokeLinecap="round" />
      {/* heartbeat */}
      <path
        d="M10.5 36.6h6.1l2.1-3.4 2.6 6 2.8-8.1 2.5 5.5 1.6-2.4h7.3"
        stroke="#0E7A5F"
        strokeWidth="1.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Wordmark({ compact = false }: { compact?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <Logo className="h-9 w-9 shrink-0" />
      <span className="flex flex-col leading-none">
        <span
          className="font-display text-[1.25rem] font-semibold uppercase tracking-[0.14em] text-ink"
          style={{ fontFamily: "var(--font-display), 'Archivo Narrow', sans-serif" }}
        >
          Sanzira
        </span>
        {!compact && (
          <span className="mt-1 text-[0.5625rem] font-medium uppercase tracking-[0.2em] text-ink-soft">
            Healthcare Pvt. Ltd.
          </span>
        )}
      </span>
    </span>
  );
}
