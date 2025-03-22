# VaR calculation strategies (Historical, Parametric, Monte Carlo)
#
# This package implements the Strategy pattern for Value-at-Risk computation.
# Each strategy provides a different approach to estimating portfolio risk:
# - HistoricalVaR: uses historical return distributions
# - ParametricVaR: assumes normal distribution of returns
# - MonteCarloVaR: simulates future price paths via random sampling
