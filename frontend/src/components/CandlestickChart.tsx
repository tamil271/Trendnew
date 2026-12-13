import { useEffect, useRef } from "react";
import { createChart, ColorType } from "lightweight-charts";

export interface CandlePoint {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
}

interface Props {
  candles: CandlePoint[];
  theme?: "dark" | "light";
  height?: number;
  chartType?: "candlestick" | "line" | "area";
  showSma20?: boolean;
  showBollinger?: boolean;
}

export function CandlestickChart({
  candles,
  theme = "dark",
  height = 340,
  chartType = "candlestick",
  showSma20 = false,
  showBollinger = false,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || candles.length === 0) return;

    const isDark = theme === "dark";
    const chart = createChart(el, {
      height,
      layout: {
        background: { type: ColorType.Solid, color: isDark ? "#0f172a" : "#ffffff" },
        textColor: isDark ? "#94a3b8" : "#334155",
      },
      grid: {
        vertLines: { color: isDark ? "#1e293b" : "#e2e8f0" },
        horzLines: { color: isDark ? "#1e293b" : "#e2e8f0" },
      },
      timeScale: { timeVisible: true, borderColor: isDark ? "#334155" : "#cbd5e1" },
      rightPriceScale: { borderColor: isDark ? "#334155" : "#cbd5e1" },
    });

    const formatted = candles
      .map((c) => {
        const sec = Math.floor(new Date(c.timestamp).getTime() / 1000);
        return { time: sec as any, open: c.open, high: c.high, low: c.low, close: c.close };
      })
      .filter((c) => Number.isFinite(c.time))
      .sort((a, b) => a.time - b.time);

    const dedup: typeof formatted = [];
    let lastT = -1;
    for (const item of formatted) {
      if (item.time > lastT) {
        dedup.push(item);
        lastT = item.time;
      }
    }

    if (chartType === "line") {
      const s = chart.addLineSeries({ color: "#38bdf8", lineWidth: 2 });
      s.setData(dedup.map((d) => ({ time: d.time, value: d.close })));
    } else if (chartType === "area") {
      const s = chart.addAreaSeries({
        lineColor: "#38bdf8",
        topColor: "rgba(56, 189, 248, 0.35)",
        bottomColor: "rgba(56, 189, 248, 0.02)",
      });
      s.setData(dedup.map((d) => ({ time: d.time, value: d.close })));
    } else {
      const s = chart.addCandlestickSeries({
        upColor: "#10b981",
        downColor: "#ef4444",
        borderVisible: false,
        wickUpColor: "#10b981",
        wickDownColor: "#ef4444",
      });
      s.setData(dedup);
    }

    if ((showSma20 || showBollinger) && dedup.length >= 20) {
      const smaData: { time: any; value: number }[] = [];
      const upperData: { time: any; value: number }[] = [];
      const lowerData: { time: any; value: number }[] = [];
      for (let i = 19; i < dedup.length; i++) {
        const slice = dedup.slice(i - 19, i + 1).map((x) => x.close);
        const mean = slice.reduce((a, b) => a + b, 0) / 20;
        const std = Math.sqrt(slice.reduce((a, b) => a + (b - mean) ** 2, 0) / 20);
        smaData.push({ time: dedup[i].time, value: mean });
        upperData.push({ time: dedup[i].time, value: mean + 2 * std });
        lowerData.push({ time: dedup[i].time, value: mean - 2 * std });
      }
      if (showSma20) {
        const smaLine = chart.addLineSeries({ color: "#f59e0b", lineWidth: 1 });
        smaLine.setData(smaData);
      }
      if (showBollinger) {
        const uLine = chart.addLineSeries({ color: "#a855f7", lineWidth: 1, lineStyle: 2 });
        const lLine = chart.addLineSeries({ color: "#a855f7", lineWidth: 1, lineStyle: 2 });
        uLine.setData(upperData);
        lLine.setData(lowerData);
      }
    }

    chart.timeScale().fitContent();

    const ro = new ResizeObserver(() => {
      if (el) chart.applyOptions({ width: el.clientWidth });
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, [candles, theme, height, chartType, showSma20, showBollinger]);

  if (candles.length === 0) {
    return (
      <div
        style={{ height }}
        className="flex items-center justify-center rounded border border-slate-800 bg-slate-900/60 text-sm text-slate-400"
      >
        No OHLCV candle data available from configured market providers.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full overflow-hidden rounded border border-slate-800" />;
}
