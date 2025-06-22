"use client";

import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";
import { useState } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import { formatCurrency, formatPercent, formatNumber } from "@/lib/format";
import type { HoldingDetail } from "@/types/api";

type SortField = "symbol" | "market_value" | "gain_loss_percent" | "weight";
type SortDir = "asc" | "desc";

interface HoldingsTableProps {
  holdings: HoldingDetail[] | undefined;
  isLoading: boolean;
}

export function HoldingsTable({ holdings, isLoading }: HoldingsTableProps) {
  const [sortField, setSortField] = useState<SortField>("market_value");
  const [sortDir, setSortDir] = useState<SortDir>("desc");

  function toggleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir("desc");
    }
  }

  const sorted = holdings
    ? [...holdings].sort((a, b) => {
        const aVal = a[sortField] ?? 0;
        const bVal = b[sortField] ?? 0;
        if (typeof aVal === "string" && typeof bVal === "string") {
          return sortDir === "asc"
            ? aVal.localeCompare(bVal)
            : bVal.localeCompare(aVal);
        }
        return sortDir === "asc"
          ? (aVal as number) - (bVal as number)
          : (bVal as number) - (aVal as number);
      })
    : [];

  if (isLoading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    );
  }

  if (!holdings || holdings.length === 0) {
    return (
      <div className="py-8 text-center text-muted-foreground">
        No holdings yet. Add a transaction to get started.
      </div>
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <SortableHeader
            label="Symbol"
            field="symbol"
            currentField={sortField}
            currentDir={sortDir}
            onToggle={toggleSort}
          />
          <TableHead className="text-right">Qty</TableHead>
          <TableHead className="text-right">Avg Cost</TableHead>
          <TableHead className="text-right">Price</TableHead>
          <SortableHeader
            label="Market Value"
            field="market_value"
            currentField={sortField}
            currentDir={sortDir}
            onToggle={toggleSort}
            className="text-right"
          />
          <SortableHeader
            label="Gain/Loss"
            field="gain_loss_percent"
            currentField={sortField}
            currentDir={sortDir}
            onToggle={toggleSort}
            className="text-right"
          />
          <SortableHeader
            label="Weight"
            field="weight"
            currentField={sortField}
            currentDir={sortDir}
            onToggle={toggleSort}
            className="text-right"
          />
        </TableRow>
      </TableHeader>
      <TableBody>
        {sorted.map((h) => {
          const isPositive = (h.gain_loss ?? 0) >= 0;
          return (
            <TableRow key={h.id}>
              <TableCell className="font-medium">{h.symbol}</TableCell>
              <TableCell className="text-right font-mono-tabular">
                {formatNumber(h.quantity)}
              </TableCell>
              <TableCell className="text-right font-mono-tabular">
                {formatCurrency(h.average_cost)}
              </TableCell>
              <TableCell className="text-right font-mono-tabular">
                {h.current_price != null
                  ? formatCurrency(h.current_price)
                  : "—"}
              </TableCell>
              <TableCell className="text-right font-mono-tabular">
                {h.market_value != null
                  ? formatCurrency(h.market_value)
                  : "—"}
              </TableCell>
              <TableCell className="text-right">
                {h.gain_loss != null ? (
                  <div className="flex items-center justify-end gap-2">
                    <span
                      className={cn(
                        "font-mono-tabular text-sm",
                        isPositive ? "price-gain" : "price-loss"
                      )}
                    >
                      {formatCurrency(Math.abs(h.gain_loss))}
                    </span>
                    <Badge
                      variant={isPositive ? "default" : "destructive"}
                      className="text-xs"
                    >
                      {isPositive ? (
                        <ArrowUp className="mr-0.5 h-2.5 w-2.5" />
                      ) : (
                        <ArrowDown className="mr-0.5 h-2.5 w-2.5" />
                      )}
                      {formatPercent(Math.abs(h.gain_loss_percent ?? 0))}
                    </Badge>
                  </div>
                ) : (
                  "—"
                )}
              </TableCell>
              <TableCell className="text-right font-mono-tabular text-muted-foreground">
                {h.weight != null ? formatPercent(h.weight) : "—"}
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}

function SortableHeader({
  label,
  field,
  currentField,
  currentDir,
  onToggle,
  className,
}: {
  label: string;
  field: SortField;
  currentField: SortField;
  currentDir: SortDir;
  onToggle: (field: SortField) => void;
  className?: string;
}) {
  const isActive = currentField === field;
  return (
    <TableHead className={className}>
      <button
        onClick={() => onToggle(field)}
        className="flex items-center gap-1 hover:text-foreground"
      >
        {label}
        {isActive ? (
          currentDir === "asc" ? (
            <ArrowUp className="h-3 w-3" />
          ) : (
            <ArrowDown className="h-3 w-3" />
          )
        ) : (
          <ArrowUpDown className="h-3 w-3 opacity-50" />
        )}
      </button>
    </TableHead>
  );
}
