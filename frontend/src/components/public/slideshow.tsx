"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

const SECONDS = 7;
const REDUCED = "(prefers-reduced-motion: reduce)";

function watchMotion(changed: () => void) {
  const query = window.matchMedia(REDUCED);
  query.addEventListener("change", changed);
  return () => query.removeEventListener("change", changed);
}

type Props = {
  slides: { id: string; content: React.ReactNode }[];
  labels: { slideshow: string; previous: string; next: string; pause: string; play: string };
};

export function Slideshow({ slides, labels }: Props) {
  const [current, setCurrent] = useState(0);
  const [choice, setChoice] = useState<boolean | null>(null);
  const [held, setHeld] = useState(false);
  const reduced = useSyncExternalStore(
    watchMotion,
    () => window.matchMedia(REDUCED).matches,
    () => true,
  );
  const count = slides.length;
  const playing = choice ?? !reduced;
  const active = current % count;
  const go = (index: number) => setCurrent((index + count) % count);

  useEffect(() => {
    if (!playing || held || count < 2) return;
    const timer = setTimeout(() => setCurrent((active + 1) % count), SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [active, playing, held, count]);

  const control = "h-11 min-w-11 rounded-full bg-black/60 px-4 text-sm font-bold text-white hover:bg-black";
  return (
    <section
      aria-roledescription="carousel"
      aria-label={labels.slideshow}
      className="bg-ink relative text-white"
      // Hold still while someone is pointing at it or using it with a keyboard.
      onMouseEnter={() => setHeld(true)}
      onMouseLeave={() => setHeld(false)}
      onFocus={(event) => setHeld(event.target.matches(":focus-visible"))}
      onBlur={() => setHeld(false)}
    >
      <div className="grid">
        {slides.map((slide, index) => (
          <div
            key={slide.id}
            role="group"
            aria-label={`${index + 1} / ${count}`}
            inert={index !== active}
            className={`relative col-start-1 row-start-1 transition-opacity duration-700 motion-reduce:transition-none ${
              index === active ? "opacity-100" : "opacity-0"
            }`}
          >
            {slide.content}
          </div>
        ))}
      </div>
      {count > 1 && (
        <div className="max-w-page absolute inset-x-0 bottom-3 mx-auto flex flex-wrap items-center gap-2 px-4 md:px-8 lg:px-12">
          <button type="button" className={control} aria-label={labels.previous} onClick={() => go(active - 1)}>
            ‹
          </button>
          <button type="button" className={control} onClick={() => setChoice(!playing)}>
            {playing ? labels.pause : labels.play}
          </button>
          <button type="button" className={control} aria-label={labels.next} onClick={() => go(active + 1)}>
            ›
          </button>
          <div className="ml-2 flex">
            {slides.map((slide, index) => (
              <button
                key={slide.id}
                type="button"
                aria-label={`${index + 1} / ${count}`}
                aria-current={index === active}
                onClick={() => go(index)}
                className="group flex h-11 w-7 items-center justify-center"
              >
                <span className="h-2.5 w-2.5 rounded-full bg-white/45 group-aria-[current=true]:bg-white" />
              </button>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
