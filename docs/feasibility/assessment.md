# Initial feasibility assessment

The code can compare assumed link configurations; it cannot establish that OMA
is physically or economically feasible. Converter delay and laser idle power
can dominate short links. WDM can raise raw capacity, but channel electronics,
loss budget, thermal stabilization and protocol adaptation need independent budgets.

The benchmark exports every configured operating point and conditional sampled
break-even result. Do not generalize a favorable or unfavorable sample to a
technology conclusion. The default scenarios intentionally lack device calibration.

Priorities: verify endpoint access and timing, obtain trace/transceiver data,
measure loss/coupling and full electrical input power, then fit parameters with
uncertainty bounds. A controlled point-to-point prototype is preferable to claiming
a full-board replacement before these questions are resolved. No production PCB,
processor socket integration or commercial protocol bridge is specified.
