const ink = "#1A1A1A";
const text = "#333333";
const muted = "#999999";
const line = "#E5E5E5";
const matcha = "#C3D8A5";
const deep = "#5F7A48";
const shades = ["#8FAF6E", "#6E8A55", "#5F7A48", "#4F6840", "#3E5434", "#2C3B24"];

const axis = {
  axisLine: { lineStyle: { color: muted, width: 1 } },
  axisTick: { show: false },
  axisLabel: { color: text, fontSize: 12, hideOverlap: true },
  splitLine: { lineStyle: { color: line, width: 1 } },
};

const tooltip = {
  backgroundColor: "#FFFFFF",
  borderColor: line,
  borderWidth: 1,
  textStyle: { color: text, fontSize: 13 },
  extraCssText: "box-shadow: none; border-radius: 0;",
};

export function yearLine(rows) {
  return {
    color: [deep],
    animation: false,
    aria: { enabled: true },
    tooltip,
    grid: { left: 52, right: 16, top: 24, bottom: 36 },
    xAxis: { type: "category", data: rows.map((row) => row.year), ...axis, splitLine: { show: false } },
    yAxis: { type: "value", min: 0, ...axis },
    series: [
      {
        type: "line",
        name: "有效作品",
        data: rows.map((row) => row.count),
        symbol: "circle",
        symbolSize: 5,
        showSymbol: false,
        lineStyle: { width: 1.5, color: deep },
        itemStyle: { color: deep },
        areaStyle: { color: "#F3F6EE" },
      },
    ],
  };
}

export function fieldBar(rows) {
  const ordered = [...rows].sort((a, b) => a.count - b.count);
  return {
    color: [matcha],
    animation: false,
    aria: { enabled: true },
    tooltip,
    grid: { left: 168, right: 24, top: 16, bottom: 28 },
    xAxis: { type: "value", min: 0, ...axis },
    yAxis: {
      type: "category",
      data: ordered.map((row) => row.field_name || row.language || row.type),
      ...axis,
      splitLine: { show: false },
      axisLabel: { color: text, fontSize: 12, width: 150, overflow: "truncate" },
    },
    series: [
      {
        type: "bar",
        data: ordered.map((row) => row.count),
        barMaxWidth: 16,
        itemStyle: { color: matcha, borderColor: deep, borderWidth: 1 },
        emphasis: { disabled: true },
      },
    ],
  };
}

export function sixLines(payload) {
  return {
    color: shades,
    animation: false,
    aria: { enabled: true },
    tooltip,
    legend: { bottom: 0, textStyle: { color: text, fontSize: 12 }, icon: "rect", itemWidth: 14, itemHeight: 8 },
    grid: { left: 52, right: 16, top: 24, bottom: 72 },
    xAxis: { type: "category", data: payload.years, ...axis, splitLine: { show: false } },
    yAxis: { type: "value", min: 0, ...axis },
    series: (payload.series || []).map((item, index) => ({
      type: "line",
      name: item.field_name,
      data: item.counts,
      symbol: "none",
      lineStyle: { width: 1.5, color: shades[index % shades.length] },
      itemStyle: { color: shades[index % shades.length] },
    })),
  };
}

export { ink, text, muted, line, matcha, deep };
