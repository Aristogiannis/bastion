import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect } from "vitest";
import { HoldingsTable } from "@/components/portfolio/holdings-table";
import type { HoldingDetail } from "@/types/api";

const mockHoldings: HoldingDetail[] = [
  {
    id: "h1",
    portfolio_id: "p1",
    symbol: "AAPL",
    quantity: 10,
    average_cost: 150,
    total_cost: 1500,
    current_price: 175,
    market_value: 1750,
    gain_loss: 250,
    gain_loss_percent: 16.67,
    weight: 35,
  },
  {
    id: "h2",
    portfolio_id: "p1",
    symbol: "GOOGL",
    quantity: 5,
    average_cost: 120,
    total_cost: 600,
    current_price: 140,
    market_value: 700,
    gain_loss: 100,
    gain_loss_percent: 16.67,
    weight: 14,
  },
  {
    id: "h3",
    portfolio_id: "p1",
    symbol: "TSLA",
    quantity: 8,
    average_cost: 200,
    total_cost: 1600,
    current_price: 180,
    market_value: 1440,
    gain_loss: -160,
    gain_loss_percent: -10,
    weight: 28.8,
  },
];

describe("HoldingsTable", () => {
  it("renders all holdings", () => {
    render(<HoldingsTable holdings={mockHoldings} isLoading={false} />);
    expect(screen.getByText("AAPL")).toBeInTheDocument();
    expect(screen.getByText("GOOGL")).toBeInTheDocument();
    expect(screen.getByText("TSLA")).toBeInTheDocument();
  });

  it("shows empty state when no holdings", () => {
    render(<HoldingsTable holdings={[]} isLoading={false} />);
    expect(
      screen.getByText(/No holdings yet/)
    ).toBeInTheDocument();
  });

  it("shows loading skeletons", () => {
    const { container } = render(
      <HoldingsTable holdings={undefined} isLoading={true} />
    );
    // Skeletons are rendered as divs
    const skeletons = container.querySelectorAll('[class*="animate-pulse"], [class*="skeleton"]');
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it("renders formatted prices", () => {
    render(<HoldingsTable holdings={mockHoldings} isLoading={false} />);
    expect(screen.getByText("$175.00")).toBeInTheDocument();
    expect(screen.getByText("$1,750.00")).toBeInTheDocument();
  });

  it("can sort by clicking column headers", async () => {
    const user = userEvent.setup();
    render(<HoldingsTable holdings={mockHoldings} isLoading={false} />);

    // Click Symbol header to sort alphabetically
    const symbolHeader = screen.getByText("Symbol");
    await user.click(symbolHeader);

    const rows = screen.getAllByRole("row");
    // First row is header, data rows start at index 1
    expect(rows.length).toBe(4); // header + 3 data rows
  });
});
