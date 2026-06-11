import React, { useState } from "react";
import { SHUGIIN } from "./data/shugiin.js";
import { SANGIIN } from "./data/sangiin.js";
import { SHUGIIN_CABINETS, SANGIIN_CABINETS } from "./data/cabinets.js";
import WINNERS from "./data/winners.json";
import Timeline from "./components/Timeline.jsx";
import ElectionDetail from "./components/ElectionDetail.jsx";
import PartyPanel from "./components/PartyPanel.jsx";

const CHAMBERS = {
  shugiin: {
    label: "衆議院議員総選挙",
    short: "衆議院",
    data: SHUGIIN,
    cabinets: SHUGIIN_CABINETS,
  },
  sangiin: {
    label: "参議院議員通常選挙",
    short: "参議院",
    data: SANGIIN,
    cabinets: SANGIIN_CABINETS,
  },
};

export default function App() {
  const [chamber, setChamber] = useState("shugiin");
  const [selected, setSelected] = useState({ shugiin: 51, sangiin: 27 });
  const [party, setParty] = useState(null);

  const { label, data, cabinets } = CHAMBERS[chamber];
  const election = data.find((e) => e.no === selected[chamber]) ?? data[data.length - 1];

  const selectElection = (no) => {
    setSelected((prev) => ({ ...prev, [chamber]: no }));
    setParty(null);
  };

  const switchChamber = (key) => {
    setChamber(key);
    setParty(null);
  };

  return (
    <div className="app">
      <header className="masthead">
        <span className="seal" aria-hidden="true">選</span>
        <div>
          <h1>日本選挙史</h1>
          <p className="masthead-sub">帝國議會開設より令和まで ── 一八九〇 〜 二〇二六</p>
        </div>
        <nav className="chamber-tabs" aria-label="議院切り替え">
          {Object.entries(CHAMBERS).map(([key, c]) => (
            <button
              key={key}
              type="button"
              className={"tab" + (chamber === key ? " is-active" : "")}
              onClick={() => switchChamber(key)}
            >
              {c.short}
            </button>
          ))}
        </nav>
      </header>

      {chamber === "sangiin" && (
        <aside className="chamber-note">
          <strong>上院のあゆみ</strong>
          1890〜1947年の上院は<b>貴族院</b>（皇族・華族・勅任議員で構成され、選挙は行われなかった）。
          日本国憲法の施行に伴い1947年に全議員公選の<b>参議院</b>が設置された。
        </aside>
      )}

      <Timeline
        elections={data}
        selectedNo={election.no}
        onSelect={selectElection}
      />

      <main className="stage">
        <ElectionDetail
          key={`${chamber}-${election.no}`}
          election={election}
          chamberLabel={label}
          cabinet={cabinets[election.no]}
          selectedParty={party}
          onSelectParty={(p) => setParty((cur) => (cur === p ? null : p))}
        />
        <PartyPanel
          election={election}
          party={party}
          importedWinners={WINNERS[chamber]?.[String(election.no)]}
          onClose={() => setParty(null)}
        />
      </main>

      <footer className="colophon">
        <p>
          議席数・投票率・有権者数は概数を含みます。正確な数値は総務省統計局・
          国立国会図書館・各議院の公式資料をご確認ください。
          参議院の議席数は改選分（第1回のみ全議席）。
          当選者名簿は
          <a href="https://ja.wikipedia.org/" target="_blank" rel="noreferrer">
            Wikipedia日本語版
          </a>
          より取得（CC BY-SA 4.0）。
        </p>
      </footer>
    </div>
  );
}
