"use client";

import { useState } from "react";
import { initials } from "@/lib/utils";

export function ProductGallery({
  images,
  name,
  formulation,
  packSize,
}: {
  images: string[];
  name: string;
  formulation: string;
  packSize: string;
}) {
  const [active, setActive] = useState(0);
  const current = images[active];

  const alt = (index: number) =>
    `${name}${formulation ? ` ${formulation}` : ""}${index === 0 && packSize ? `, pack ${packSize}` : ""} | Sanzira Healthcare`;

  return (
    <div>
      <div className="relative flex aspect-[4/3] items-center justify-center overflow-hidden border border-line bg-paper-2">
        {current ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={current} alt={alt(active)} className="h-full w-full object-contain p-4" />
        ) : (
          <div className="flex flex-col items-center gap-3">
            <span
              aria-hidden
              className="font-display text-5xl tracking-[0.08em] text-ink/20"
              style={{ fontFamily: "var(--font-display), 'Archivo Narrow', sans-serif" }}
            >
              {initials(name) || "SZ"}
            </span>
            <span className="text-[0.6875rem] uppercase tracking-[0.18em] text-ink-soft">
              Product image pending
            </span>
          </div>
        )}
      </div>

      {images.length > 1 && (
        <div className="mt-3 grid grid-cols-5 gap-2" role="tablist" aria-label="Product images">
          {images.map((image, index) => (
            <button
              key={image}
              type="button"
              role="tab"
              aria-selected={index === active}
              aria-label={`Show image ${index + 1}`}
              onClick={() => setActive(index)}
              className={`aspect-square overflow-hidden border bg-paper-2 ${
                index === active ? "border-accent" : "border-line hover:border-ink/30"
              }`}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={image} alt="" className="h-full w-full object-cover" loading="lazy" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
