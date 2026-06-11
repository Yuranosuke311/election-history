import React, { useEffect, useRef } from "react";
import { eraOf } from "../utils.js";
import { partyColor } from "../data/parties.js";

export default function Timeline({ elections, selectedNo, onSelect }) {
  const ref = useRef(null);

  useEffect(() => {
    const el = ref.current?.querySelector(".is-selected");
    el?.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
  }, [selectedNo, elections]);

  return (
    <nav className="timeline" ref={ref} aria-label="選挙年表">
      {elections.map((e) => {
        const era = eraOf(e.date);
        const top = e.results[0];
        return (
          <button
            key={e.no}
            type="button"
            className={"tl-card" + (e.no === selectedNo ? " is-selected" : "")}
            style={{ "--era": era.color }}
            onClick={() => onSelect(e.no)}
          >
            <span className="tl-era">{era.name}</span>
            <span className="tl-year">{e.date.slice(0, 4)}</span>
            <span className="tl-no">第{e.no}回</span>
            <span
              className="tl-winner"
              style={{ background: partyColor(top[0]) }}
              title={`第一党: ${top[0]}`}
            />
          </button>
        );
      })}
    </nav>
  );
}
