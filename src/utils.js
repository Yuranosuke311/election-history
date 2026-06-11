// 元号・共通ユーティリティ

export const ERAS = [
  { name: "明治", until: "1912-07-30", color: "#8a6e3a" },
  { name: "大正", until: "1926-12-25", color: "#3e8e7e" },
  { name: "昭和（戦前）", until: "1945-08-15", color: "#6e6a5e" },
  { name: "昭和（戦後）", until: "1989-01-08", color: "#3e6b9e" },
  { name: "平成", until: "2019-05-01", color: "#6b4f9e" },
  { name: "令和", until: "9999-12-31", color: "#c73e2e" },
];

export function eraOf(dateStr) {
  return ERAS.find((e) => dateStr < e.until) ?? ERAS[ERAS.length - 1];
}

export function formatDate(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return `${y}年${m}月${d}日`;
}

export function totalSeats(election) {
  return election.results.reduce((sum, [, n]) => sum + n, 0);
}
