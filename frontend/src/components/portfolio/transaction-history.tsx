"use client";

import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { formatCurrency, formatDateTime, formatNumber } from "@/lib/format";
import type { Transaction } from "@/types/api";

interface TransactionHistoryProps {
  transactions: Transaction[] | undefined;
  isLoading: boolean;
}

const typeBadgeVariant: Record<string, "default" | "secondary" | "outline"> = {
  BUY: "default",
  SELL: "secondary",
  DIVIDEND: "outline",
};

export function TransactionHistory({
  transactions,
  isLoading,
}: TransactionHistoryProps) {
  if (isLoading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    );
  }

  if (!transactions || transactions.length === 0) {
    return (
      <div className="py-8 text-center text-muted-foreground">
        No transactions recorded yet.
      </div>
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Date</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Symbol</TableHead>
          <TableHead className="text-right">Qty</TableHead>
          <TableHead className="text-right">Price</TableHead>
          <TableHead className="text-right">Total</TableHead>
          <TableHead>Notes</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {transactions.map((tx) => (
          <TableRow key={tx.id}>
            <TableCell className="text-muted-foreground">
              {formatDateTime(tx.executed_at)}
            </TableCell>
            <TableCell>
              <Badge variant={typeBadgeVariant[tx.transaction_type]}>
                {tx.transaction_type}
              </Badge>
            </TableCell>
            <TableCell className="font-medium">{tx.symbol}</TableCell>
            <TableCell className="text-right font-mono-tabular">
              {formatNumber(tx.quantity)}
            </TableCell>
            <TableCell className="text-right font-mono-tabular">
              {formatCurrency(tx.price)}
            </TableCell>
            <TableCell className="text-right font-mono-tabular font-medium">
              {formatCurrency(tx.total_cost)}
            </TableCell>
            <TableCell className="max-w-[200px] truncate text-muted-foreground">
              {tx.notes || "—"}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
