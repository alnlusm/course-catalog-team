"use client"; 

import { useEffect } from "react";
import { Button } from "@/components/ui/button";

export default function Error({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <section className="max-w-2xl">
      <h1 className="font-serif text-3xl text-ink">Something went wrong</h1>
      <p className="mt-2 text-ink-soft">
        Could not load the data. The server may be unavailable, try again in a minute.
      </p>
      <Button
        variant="outline"
        onClick={() => retry()}
        className="mt-6 border-blush-300 bg-blush-100 text-rosewood hover:bg-blush-200 hover:text-rosewood"
      >
        Try again
      </Button>
    </section>
  );
}
