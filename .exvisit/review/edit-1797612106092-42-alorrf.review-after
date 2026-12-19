/** Line illustrations: blister lattice, capsule geometry, molecule chain. No stock photos. */

export function BlisterIllustration({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 360 300" className={className} role="img" aria-label="Illustration of a blister pack lattice" fill="none">
      <rect x="24" y="24" width="312" height="252" stroke="#0A1F33" strokeOpacity="0.18" strokeWidth="1" />
      <g stroke="#0A1F33" strokeOpacity="0.35" strokeWidth="1">
        {[0, 1, 2, 3].map((row) =>
          [0, 1, 2, 3, 4].map((col) => (
            <rect
              key={`${row}-${col}`}
              x={48 + col * 54}
              y={56 + row * 54}
              width="40"
              height="40"
              rx="20"
            />
          )),
        )}
      </g>
      <g fill="#0E7A5F" fillOpacity="0.12" stroke="#0E7A5F" strokeWidth="1.2">
        <rect x="102" y="164" width="40" height="40" rx="20" />
        <rect x="210" y="110" width="40" height="40" rx="20" />
      </g>
      <path
        d="M24 288h60l14-22 16 40 18-56 15 38 11-16h44l12-18 14 34 16-30h106"
        stroke="#0E7A5F"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function CapsuleIllustration({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 200 120" className={className} role="img" aria-label="Illustration of a capsule" fill="none">
      <rect x="30" y="42" width="140" height="42" rx="21" stroke="#0A1F33" strokeWidth="1.5" />
      <path d="M100 42v42" stroke="#0A1F33" strokeWidth="1.5" />
      <path d="M30 63a21 21 0 0 1 21-21h49v42H51a21 21 0 0 1-21-21Z" fill="#0E7A5F" fillOpacity="0.14" />
      <circle cx="60" cy="63" r="2" fill="#0E7A5F" />
      <circle cx="72" cy="63" r="2" fill="#0E7A5F" />
      <circle cx="84" cy="63" r="2" fill="#0E7A5F" />
    </svg>
  );
}

export function MoleculeIllustration({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 240 160" className={className} role="img" aria-label="Illustration of a molecular chain" fill="none">
      <path d="M40 110 90 60l56 24 54-40" stroke="#0A1F33" strokeOpacity="0.35" strokeWidth="1.4" />
      <path d="M90 60v52l56-28v58" stroke="#0A1F33" strokeOpacity="0.2" strokeWidth="1.2" />
      <g fill="#fff" stroke="#0A1F33" strokeWidth="1.4">
        <circle cx="40" cy="110" r="7" />
        <circle cx="90" cy="60" r="7" />
        <circle cx="146" cy="84" r="7" />
        <circle cx="200" cy="44" r="7" />
        <circle cx="90" cy="112" r="5" />
        <circle cx="146" cy="142" r="5" />
      </g>
      <circle cx="146" cy="84" r="7" fill="#0E7A5F" stroke="#0E7A5F" />
    </svg>
  );
}
