export function LogoMark({ size = 36 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden="true" focusable="false">
      <rect width="40" height="40" rx="12" fill="#F0581C" />
      <path
        d="M9 30 L17 16 L24 25 L31 11"
        fill="none"
        stroke="#FFD84D"
        strokeWidth="4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="31" cy="11" r="4.5" fill="#12372A" />
    </svg>
  );
}
