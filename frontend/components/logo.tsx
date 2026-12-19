import Image from "next/image";

/**
 * The official Sanzira Healthcare logo.
 *
 * The supplied artwork is a complete lockup: the lotus-and-heartbeat emblem
 * above the company name "SANZIRA HEALTHCARE PRIVATE LIMITED", inside a navy
 * border on a white field (1275 x 634, ratio 2.011:1).
 *
 * Because the legal name is part of the image, nothing renders next to it: a
 * separate text wordmark would print the company name twice.
 *
 * The file is used exactly as supplied — never cropped, recoloured or
 * recompressed. Its own white background matches the paper surfaces it sits
 * on, so no plate or styling is needed around it. Sizing is always by height
 * with `w-auto`, which keeps the aspect ratio intact.
 *
 * `unoptimized` serves the original PNG straight from /images/ instead of
 * routing it through /_next/image, whose optimiser returns 404 in production.
 * The artwork is already web-ready and displayed below its natural size, so no
 * optimisation is needed.
 */

type LogoProps = {
  className?: string;
  /** Load eagerly. Use in the header, which is above the fold on every page. */
  priority?: boolean;
};

export function Logo({ className = "h-11 w-auto", priority = false }: LogoProps) {
  return (
    <Image
      src="/images/sanzira-logo.png"
      alt="Sanzira Healthcare Private Limited"
      width={1275}
      height={634}
      priority={priority}
      unoptimized
      className={className}
    />
  );
}

/**
 * Kept as the call-site entry point used by the header, footer, 404 and admin
 * login. `compact` is the smaller header/404 size.
 */
export function Wordmark({
  compact = false,
  priority = false,
  className = "",
}: {
  compact?: boolean;
  priority?: boolean;
  className?: string;
}) {
  const size = compact ? "h-12 w-auto" : "h-14 w-auto";
  return <Logo className={[size, className].filter(Boolean).join(" ")} priority={priority} />;
}
