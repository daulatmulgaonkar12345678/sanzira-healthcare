import Link from "next/link";
import { FileQuestion } from "lucide-react";
import { Wordmark } from "@/components/logo";

/**
 * Global 404 for paths outside the public site group. The public 404 lives in
 * app/(site)/not-found.tsx and carries the full site chrome.
 */
export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-line">
        <div className="container-x flex h-16 items-center">
          <Link href="/" aria-label="Sanzira Healthcare home">
            <Wordmark />
          </Link>
        </div>
      </header>
      <main id="main" className="container-x flex flex-1 flex-col items-start justify-center py-20">
        <FileQuestion className="h-8 w-8 text-accent" aria-hidden />
        <h1 className="mt-4 text-[clamp(1.8rem,4vw,2.4rem)]">This page is not available</h1>
        <p className="lede mt-3">
          The link may be out of date. Return to the catalogue to find the product you were looking for.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/products" className="btn btn-primary">
            Browse the catalogue
          </Link>
          <Link href="/contact" className="btn btn-outline">
            Send an enquiry
          </Link>
        </div>
      </main>
    </div>
  );
}
