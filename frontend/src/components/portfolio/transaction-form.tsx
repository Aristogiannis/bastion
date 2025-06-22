"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useCreateTransaction } from "@/hooks/use-transactions";
import { useToast } from "@/hooks/use-toast";
import type { TransactionType } from "@/types/api";

const transactionSchema = z.object({
  symbol: z.string().min(1, "Symbol is required").max(10),
  transaction_type: z.enum(["BUY", "SELL", "DIVIDEND"]),
  quantity: z.number().positive("Quantity must be positive"),
  price: z.number().positive("Price must be positive"),
  notes: z.string().max(500).optional(),
});

type FormData = z.infer<typeof transactionSchema>;

interface TransactionFormProps {
  portfolioId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  defaultType?: TransactionType;
}

export function TransactionForm({
  portfolioId,
  open,
  onOpenChange,
  defaultType = "BUY",
}: TransactionFormProps) {
  const { toast } = useToast();
  const createTransaction = useCreateTransaction(portfolioId);

  const {
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(transactionSchema),
    defaultValues: {
      transaction_type: defaultType,
    },
  });

  const quantity = watch("quantity");
  const price = watch("price");
  const total = quantity && price ? quantity * price : 0;

  async function onSubmit(data: FormData) {
    try {
      await createTransaction.mutateAsync({
        ...data,
        symbol: data.symbol.toUpperCase(),
      });
      toast({
        title: "Transaction recorded",
        description: `${data.transaction_type} ${data.quantity} ${data.symbol} at $${data.price}`,
      });
      reset();
      onOpenChange(false);
    } catch {
      toast({
        title: "Error",
        description: "Failed to record transaction.",
        variant: "destructive",
      });
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Record Transaction</DialogTitle>
            <DialogDescription>
              Add a buy, sell, or dividend transaction to this portfolio.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            {/* Transaction type */}
            <div className="space-y-2">
              <Label>Type</Label>
              <div className="flex gap-2">
                {(["BUY", "SELL", "DIVIDEND"] as const).map((type) => (
                  <label
                    key={type}
                    className="flex-1"
                  >
                    <input
                      type="radio"
                      value={type}
                      {...register("transaction_type")}
                      className="peer sr-only"
                    />
                    <div className="cursor-pointer rounded-md border px-3 py-2 text-center text-sm font-medium transition-colors peer-checked:border-primary peer-checked:bg-primary/10 peer-checked:text-primary hover:bg-muted">
                      {type}
                    </div>
                  </label>
                ))}
              </div>
            </div>

            {/* Symbol */}
            <div className="space-y-2">
              <Label htmlFor="symbol">Symbol</Label>
              <Input
                id="symbol"
                placeholder="AAPL"
                className="uppercase"
                {...register("symbol")}
              />
              {errors.symbol && (
                <p className="text-xs text-destructive">
                  {errors.symbol.message}
                </p>
              )}
            </div>

            {/* Quantity + Price row */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="quantity">Quantity</Label>
                <Input
                  id="quantity"
                  type="number"
                  step="any"
                  placeholder="10"
                  {...register("quantity", { valueAsNumber: true })}
                />
                {errors.quantity && (
                  <p className="text-xs text-destructive">
                    {errors.quantity.message}
                  </p>
                )}
              </div>
              <div className="space-y-2">
                <Label htmlFor="price">Price</Label>
                <Input
                  id="price"
                  type="number"
                  step="0.01"
                  placeholder="150.00"
                  {...register("price", { valueAsNumber: true })}
                />
                {errors.price && (
                  <p className="text-xs text-destructive">
                    {errors.price.message}
                  </p>
                )}
              </div>
            </div>

            {/* Total preview */}
            {total > 0 && (
              <div className="rounded-md bg-muted p-3 text-sm">
                <span className="text-muted-foreground">Total: </span>
                <span className="font-mono-tabular font-medium">
                  ${total.toLocaleString("en-US", {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}
                </span>
              </div>
            )}

            {/* Notes */}
            <div className="space-y-2">
              <Label htmlFor="notes">Notes (optional)</Label>
              <Input
                id="notes"
                placeholder="Reason for trade..."
                {...register("notes")}
              />
            </div>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Recording..." : "Record Transaction"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
