/**
 * Zustand store for real-time market data.
 *
 * Receives price updates from WebSocket and maintains
 * a map of symbol -> latest quote with flash animation state.
 */

import { create } from "zustand";
import type { Quote } from "@/types/api";
import {
  ConnectionStatus,
  getPriceStream,
} from "@/lib/websocket-manager";

interface PriceFlash {
  direction: "up" | "down" | "none";
  timestamp: number;
}

interface MarketState {
  quotes: Record<string, Quote>;
  flashes: Record<string, PriceFlash>;
  connectionStatus: ConnectionStatus;
  watchlist: string[];

  connect: () => void;
  disconnect: () => void;
  setWatchlist: (symbols: string[]) => void;
  addToWatchlist: (symbol: string) => void;
  removeFromWatchlist: (symbol: string) => void;
}

const FLASH_DURATION = 1000;

export const useMarketStore = create<MarketState>((set, get) => ({
  quotes: {},
  flashes: {},
  connectionStatus: "disconnected",
  watchlist: ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "META", "NVDA", "SPY"],

  connect: () => {
    const stream = getPriceStream();

    stream.onStatusChange((status) => {
      set({ connectionStatus: status });
    });

    stream.onMessage((data: unknown) => {
      const msg = data as { type?: string; data?: Quote };
      if (msg.type === "price_update" && msg.data) {
        const quote = msg.data;
        const prev = get().quotes[quote.symbol];
        const direction: "up" | "down" | "none" =
          prev && quote.price !== prev.price
            ? quote.price > prev.price
              ? "up"
              : "down"
            : "none";

        set((state) => ({
          quotes: { ...state.quotes, [quote.symbol]: quote },
          flashes: {
            ...state.flashes,
            [quote.symbol]: { direction, timestamp: Date.now() },
          },
        }));

        // Clear flash after duration
        setTimeout(() => {
          set((state) => {
            const flash = state.flashes[quote.symbol];
            if (flash && Date.now() - flash.timestamp >= FLASH_DURATION) {
              const { [quote.symbol]: _, ...rest } = state.flashes;
              return { flashes: rest };
            }
            return state;
          });
        }, FLASH_DURATION);
      }
    });

    stream.connect();
    stream.subscribe(get().watchlist);
  },

  disconnect: () => {
    getPriceStream().disconnect();
  },

  setWatchlist: (symbols) => {
    const stream = getPriceStream();
    const current = get().watchlist;

    // Unsubscribe from removed
    const removed = current.filter((s) => !symbols.includes(s));
    if (removed.length) stream.unsubscribe(removed);

    // Subscribe to added
    const added = symbols.filter((s) => !current.includes(s));
    if (added.length) stream.subscribe(added);

    set({ watchlist: symbols });
  },

  addToWatchlist: (symbol) => {
    const upper = symbol.toUpperCase();
    if (get().watchlist.includes(upper)) return;
    getPriceStream().subscribe([upper]);
    set((state) => ({ watchlist: [...state.watchlist, upper] }));
  },

  removeFromWatchlist: (symbol) => {
    const upper = symbol.toUpperCase();
    getPriceStream().unsubscribe([upper]);
    set((state) => ({
      watchlist: state.watchlist.filter((s) => s !== upper),
    }));
  },
}));
