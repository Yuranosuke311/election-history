import React from "react";
import { partyColor } from "../data/parties.js";
import { totalSeats } from "../utils.js";

export default function PartyPanel({ election, party, importedWinners, onClose }) {
  if (!party) return null;
  const entry = election.results.find(([p]) => p === party);
  if (!entry) return null;
  const [, count] = entry;
  const total = totalSeats(election);
  const share = ((count / total) * 100).toFixed(1);
  const imported = importedWinners?.[party];
  const winners = imported ?? election.winners?.[party];

  return (
    <aside className="party-panel" role="dialog" aria-label={`${party}の詳細`}>
      <button type="button" className="panel-close" onClick={onClose} aria-label="閉じる">
        ×
      </button>
      <div className="panel-head">
        <span className="swatch swatch-lg" style={{ background: partyColor(party) }} />
        <h3>{party}</h3>
      </div>
      <div className="panel-stats">
        <div>
          <em>{count}</em>
          <span>議席</span>
        </div>
        <div>
          <em>{share}%</em>
          <span>議席占有率</span>
        </div>
      </div>
      <h4>当選者{winners ? `（${winners.length}名）` : ""}</h4>
      {winners ? (
        <>
          <ul className="winner-list">
            {winners.map((name, i) => (
              <li key={`${name}-${i}`}>{name}</li>
            ))}
          </ul>
          <p className="panel-note">
            {imported
              ? "出典: Wikipedia日本語版（CC BY-SA 4.0）。公認当選者のみで、追加公認・繰上当選・補欠選挙による交代は含まないため、議席数と一致しない場合がある。"
              : "※ 主要当選者の一部のみ収録。全当選者データは順次拡充予定。"}
          </p>
        </>
      ) : (
        <p className="panel-note">
          この選挙の当選者名簿は未収録。全当選者データは総務省・国立国会図書館の資料から順次取り込み予定。
        </p>
      )}
    </aside>
  );
}
