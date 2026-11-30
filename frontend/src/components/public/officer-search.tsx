"use client";

import Link from "next/link";
import { useId, useState } from "react";

export type SearchRow = { key: string; href: string; title: string; detail?: string; photo?: string | null };

/** Most results shown at once; typing more narrows them. */
const LIMIT = 50;

const plain = (value: string) => value.toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ");

/** Every typed word must appear, in any order: names are not always written the same way round. */
function matches(row: SearchRow, words: string[]) {
  const haystack = plain(`${row.title} ${row.detail ?? ""}`);
  return words.every((word) => haystack.includes(word));
}

function Rows({ rows }: { rows: SearchRow[] }) {
  return (
    <ul className="divide-border divide-y">
      {rows.map((row) => (
        <li key={row.key}>
          <Link href={row.href} className="hover:bg-green/5 flex items-center gap-3 px-4 py-3">
            {row.photo && (
              // Served by the API with its own access check, so next/image is not used.
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={row.photo}
                alt=""
                loading="lazy"
                className="size-12 rounded-full object-cover object-top"
              />
            )}
            <span>
              <span className="block font-semibold">{row.title}</span>
              {row.detail && <span className="text-secondary block text-sm">{row.detail}</span>}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

/**
 * A search box over a list of links.
 * With `people`, it behaves as a drop-down: `rows` (the units) open on focus, and typing also searches names.
 * Without it, `rows` are always listed and typing filters them.
 */
export function OfficerSearch({
  label,
  rows,
  people,
  noMatches,
  moreMatches,
}: {
  label: string;
  rows: SearchRow[];
  people?: SearchRow[];
  noMatches: string;
  moreMatches: string;
}) {
  const id = useId();
  const [query, setQuery] = useState("");
  const [focused, setFocused] = useState(false);
  const dropdown = people !== undefined;
  const words = plain(query).split(" ").filter(Boolean);
  const found = words.length ? [...rows, ...(people ?? [])].filter((row) => matches(row, words)) : rows;
  const shown = words.length && dropdown ? found.slice(0, LIMIT) : found;
  const open = !dropdown || focused;

  return (
    <div
      className="mt-6 max-w-2xl"
      onFocus={() => setFocused(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setFocused(false);
      }}
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          setQuery("");
          setFocused(false);
        }
      }}
    >
      <label htmlFor={id} className="block text-sm font-semibold">
        {label}
      </label>
      <input
        id={id}
        type="search"
        autoComplete="off"
        value={query}
        onClick={() => setFocused(true)}
        onChange={(event) => {
          setQuery(event.target.value);
          setFocused(true);
        }}
        aria-controls={`${id}-results`}
        className="border-border focus:border-green mt-1 w-full rounded-lg border-2 bg-white px-4 py-3"
      />
      <div id={`${id}-results`} aria-live="polite">
        {open && (
          // Focusable so that clicking its scroll bar does not close the list.
          <div
            tabIndex={-1}
            className={`border-border mt-2 rounded-lg border bg-white ${dropdown ? "max-h-80 overflow-y-auto shadow-lg" : ""}`}
          >
            {shown.length ? <Rows rows={shown} /> : <p className="text-secondary px-4 py-3">{noMatches}</p>}
            {found.length > shown.length && <p className="text-secondary px-4 py-3 text-sm">{moreMatches}</p>}
          </div>
        )}
      </div>
    </div>
  );
}
