"use client";

import { useEffect } from "react";
import { ArrowDown, ArrowUp, Minus, Wifi, WifiOff } from "lucide-react";
import { cn } from "@/lib/utils";
import { useMarketStore } from "@/stores/market-store";
import { formatCurrency, formatPercent } from "@/lib/format";

export function TickerStrip() {
  const {
    quotes,
    flashes,
    watchlist,
    connectionStatus,
    connect,
    disconnect,
  } = useMarketStore();

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  const isConnected = connectionStatus === "connected";

  return (
    <div className="flex items-center gap-1 overflow-x-auto border-b bg-card px-4 py-1.5">
      {/* Connection indicator */}
      <div
        className={cn(
          "mr-2 flex shrink-0 items-center gap-1 text-xs",
          isConnected ? "text-green-500" : "text-muted-foreground"
        )}
      >
        {isConnected ? (
          <Wifi className="h-3 w-3" />
        ) : (
          <WifiOff className="h-3 w-3" />
        )}
      </div>

      {/* Ticker items */}
      <div className="flex items-center gap-4">
        {watchlist.map((symbol) => {
          const quote = quotes[symbol];
          const flash = flashes[symbol];

          return (
            <TickerItem
              key={symbol}
              symbol={symbol}
              price={quote?.price}
              changePercent={quote?.change_percent}
              flashDirection={flash?.direction}
            />
          );
        })}
      </div>
    </div>
  );
}

function TickerItem({
  symbol,
  price,
  changePercent,
  flashDirection,
}: {
  symbol: string;
  price?: number;
  changePercent?: number;
  flashDirection?: "up" | "down" | "none";
}) {
  const isPositive = (changePercent ?? 0) > 0;
  const isNegative = (changePercent ?? 0) < 0;

  return (
    <div
      className={cn(
        "flex shrink-0 items-center gap-2 rounded px-2 py-0.5 text-xs transition-colors duration-300",
        flashDirection === "up" && "bg-green-500/10",
        flashDirection === "down" && "bg-red-500/10"
      )}
    >
      <span className="font-medium">{symbol}</span>
      {price != null ? (
        <>
          <span className="font-mono-tabular">{formatCurrency(price)}</span>
          <span
            className={cn(
              "flex items-center gap-0.5 font-mono-tabular",
              isPositive && "price-gain",
              isNegative && "price-loss",
              !isPositive && !isNegative && "text-muted-foreground"
            )}
          >
            {isPositive ? (
              <ArrowUp className="h-2.5 w-2.5" />
            ) : isNegative ? (
              <ArrowDown className="h-2.5 w-2.5" />
            ) : (
              <Minus className="h-2.5 w-2.5" />
            )}
            {formatPercent(Math.abs(changePercent ?? 0))}
          </span>
        </>
      ) : (
        <span className="text-muted-foreground">--</span>
      )}
    </div>
  );
}
