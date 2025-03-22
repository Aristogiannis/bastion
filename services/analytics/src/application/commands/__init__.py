# CQRS write side
#
# Command handlers for operations that mutate analytics state.
# Commands trigger computations (risk recalculation, backtests)
# and persist results for later querying.
