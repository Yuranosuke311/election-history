import React, { useMemo } from "react";
import { partyColor } from "../data/parties.js";

const W = 820;
const H = 440;
const CX = W / 2;
const CY = H - 28;

// 半円議席チャートの座席座標を生成する。
// 同心円状の列に座席を配し、角度順に並べて政党ごとの「くさび形」を作る。
function buildSeats(total) {
  const rows = Math.max(5, Math.round(Math.sqrt(total) / 1.7));
  const innerR = 0.42;
  const radii = [];
  for (let i = 0; i < rows; i += 1) {
    radii.push(innerR + ((1 - innerR) * i) / (rows - 1));
  }
  const radiusSum = radii.reduce((a, b) => a + b, 0);
  const perRow = radii.map((r) => Math.round((total * r) / radiusSum));
  let diff = total - perRow.reduce((a, b) => a + b, 0);
  for (let i = 0; diff !== 0; i = (i + 1) % rows) {
    perRow[i] += Math.sign(diff);
    diff -= Math.sign(diff);
  }
  const seats = [];
  perRow.forEach((count, rowIdx) => {
    const r = radii[rowIdx];
    for (let k = 0; k < count; k += 1) {
      const angle = count === 1 ? Math.PI / 2 : Math.PI - (Math.PI * k) / (count - 1);
      seats.push({ angle, r });
    }
  });
  seats.sort((a, b) => b.angle - a.angle || a.r - b.r);
  const maxR = CY - 26;
  const dotR = Math.max(3.2, Math.min(7.5, (maxR * (1 - innerR)) / rows / 2.6));
  return seats.map((s) => ({
    x: CX + maxR * s.r * Math.cos(s.angle),
    y: CY - maxR * s.r * Math.sin(s.angle),
    dotR,
  }));
}

export default function SeatChart({ election, selectedParty, onSelectParty }) {
  const { results } = election;
  const total = results.reduce((sum, [, n]) => sum + n, 0);

  const seats = useMemo(() => {
    const positions = buildSeats(total);
    const out = [];
    let idx = 0;
    results.forEach(([party, count]) => {
      for (let i = 0; i < count; i += 1) {
        out.push({ ...positions[idx], party });
        idx += 1;
      }
    });
    return out;
  }, [election]);

  return (
    <div className="seatchart">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`議席チャート（総議席${total}）`}
      >
        {seats.map((s, i) => {
          const active = selectedParty === null || selectedParty === s.party;
          return (
            <circle
              key={i}
              cx={s.x}
              cy={s.y}
              r={s.dotR}
              fill={partyColor(s.party)}
              opacity={active ? 1 : 0.16}
              className="seat-dot"
              onClick={() => onSelectParty(s.party)}
            />
          );
        })}
        <text x={CX} y={CY - 8} textAnchor="middle" className="seat-total">
          {total}
        </text>
        <text x={CX} y={CY + 14} textAnchor="middle" className="seat-total-label">
          議席
        </text>
      </svg>
      <ul className="legend">
        {results.map(([party, count]) => (
          <li key={party}>
            <button
              type="button"
              className={
                "legend-item" + (selectedParty === party ? " is-selected" : "")
              }
              onClick={() => onSelectParty(party)}
            >
              <span className="swatch" style={{ background: partyColor(party) }} />
              <span className="legend-name">{party}</span>
              <span className="legend-count">{count}</span>
            </button>
          </li>
        ))}
      </ul>
      <p className="legend-hint">● 色をタップすると政党の詳細・当選者を表示</p>
    </div>
  );
}
