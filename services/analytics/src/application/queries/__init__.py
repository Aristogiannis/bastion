# CQRS read side
#
# Query handlers for retrieving analytics data without side effects.
# Queries are separated from commands to allow independent scaling
# and optimization of read and write workloads.
