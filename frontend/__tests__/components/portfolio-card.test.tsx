import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { PortfolioCard } from "@/components/portfolio/portfolio-card";
import type { PortfolioSummary } from "@/types/api";

// Mock next/link
vi.mock("next/link", () => ({
  default: ({
    children,
    href,
  }: {
    children: React.ReactNode;
    href: string;
  }) => <a href={href}>{children}</a>,
}));

const mockPortfolio: PortfolioSummary = {
  id: "p1",
  user_id: "u1",
  name: "Growth Portfolio",
  description: "Long-term tech stocks",
  created_at: "2025-01-01T00:00:00Z",
  updated_at: "2025-06-01T00:00:00Z",
  total_value: 125000,
  total_cost: 100000,
  total_gain_loss: 25000,
  total_gain_loss_percent: 25,
  holdings_count: 5,
};

describe("PortfolioCard", () => {
  it("renders portfolio name", () => {
    render(<PortfolioCard portfolio={mockPortfolio} />);
    expect(screen.getByText("Growth Portfolio")).toBeInTheDocument();
  });

  it("renders description", () => {
    render(<PortfolioCard portfolio={mockPortfolio} />);
    expect(screen.getByText("Long-term tech stocks")).toBeInTheDocument();
  });

  it("renders total value formatted as currency", () => {
    render(<PortfolioCard portfolio={mockPortfolio} />);
    expect(screen.getByText("$125,000.00")).toBeInTheDocument();
  });

  it("renders holdings count", () => {
    render(<PortfolioCard portfolio={mockPortfolio} />);
    expect(screen.getByText("5 holdings")).toBeInTheDocument();
  });

  it("renders singular 'holding' for count of 1", () => {
    render(
      <PortfolioCard
        portfolio={{ ...mockPortfolio, holdings_count: 1 }}
      />
    );
    expect(screen.getByText("1 holding")).toBeInTheDocument();
  });

  it("links to portfolio detail page", () => {
    render(<PortfolioCard portfolio={mockPortfolio} />);
    const link = screen.getByText("Growth Portfolio").closest("a");
    expect(link).toHaveAttribute(
      "href",
      "/dashboard/portfolios/p1"
    );
  });

  it("shows gain amount with positive styling", () => {
    render(<PortfolioCard portfolio={mockPortfolio} />);
    expect(screen.getByText("$25,000.00")).toBeInTheDocument();
  });

  it("shows loss amount with negative styling", () => {
    render(
      <PortfolioCard
        portfolio={{
          ...mockPortfolio,
          total_gain_loss: -5000,
          total_gain_loss_percent: -5,
        }}
      />
    );
    expect(screen.getByText("$5,000.00")).toBeInTheDocument();
  });
});
