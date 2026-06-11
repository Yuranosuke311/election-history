import React from "react";
import { eraOf, formatDate } from "../utils.js";
import SeatChart from "./SeatChart.jsx";

function Fact({ label, children }) {
  return (
    <div className="fact">
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

export default function ElectionDetail({ election, chamberLabel, cabinet, selectedParty, onSelectParty }) {
  const era = eraOf(election.date);
  const prewar = election.date < "1947-05-03";
  return (
    <section className="detail">
      <header className="detail-head">
        <div className="detail-title">
          <span className="era-stamp" style={{ "--era": era.color }}>
            {era.name}
          </span>
          <h2>
            第{election.no}回 {chamberLabel}
          </h2>
          <p className="detail-date">
            {formatDate(election.date)} 執行
            {prewar && <span className="diet-note">｜帝国議会（上院は非公選の貴族院）</span>}
          </p>
        </div>
        <div className="turnout">
          <span className="turnout-num">
            {election.turnout != null ? election.turnout.toFixed(2) : "—"}
            <small>%</small>
          </span>
          <span className="turnout-label">投票率</span>
          <span className="turnout-bar">
            <span
              style={{ width: `${Math.min(100, election.turnout ?? 0)}%` }}
            />
          </span>
        </div>
      </header>

      <dl className="facts">
        {cabinet && <Fact label="選挙時の内閣">{cabinet}</Fact>}
        <Fact label="選挙制度">{election.system}</Fact>
        <Fact label="選挙権">{election.suffrage}</Fact>
        <Fact label="有権者数">{election.electorate}</Fact>
        <Fact label="定数">{election.seats}</Fact>
        <Fact label="主な争点・出来事">{election.issues}</Fact>
      </dl>

      <SeatChart
        election={election}
        selectedParty={selectedParty}
        onSelectParty={onSelectParty}
      />
    </section>
  );
}
