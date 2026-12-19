import Link from "next/link";
import { FileQuestion } from "lucide-react";

export default function NotFound() {
  return (
    <div className="container-x flex min-h-[50vh] flex-col items-start justify-center py-20">
      <FileQuestion className="h-8 w-8 text-accent" aria-hidden />
      <h1 className="mt-4 text-[clamp(1.8rem,4vw,2.4rem)]">This page is not available</h1>
      <p className="lede mt-3">
        The link may be out of date, or the product may no longer be published in the Sanzira catalogue.
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <Link href="/products" className="btn btn-primary">
          Browse the catalogue
        </Link>
        <Link href="/contact" className="btn btn-outline">
          Send an enquiry
        </Link>
      </div>
    </div>
  );
}
