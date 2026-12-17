# Wind-Aware Mission Energy Validation (WP2)

## 1. Consistent Wind-Aware Model
`FeasibilityChecker.check(uav, tasks, now, wind=self.wind.vec)` is used consistently across:
- Initial task allocation (`graph_builder.py` / `simulator.py`)
- En-route feasibility rechecking (`_recheck_en_route()`)
- Task chaining (`_complete()`)
- Recovery takeovers (`_check_recovery_takeovers()`)

Directional ground-speed projection $v_{\text{eff}} = \max(0.1 v, v + \hat{d} \cdot w)$ increases estimated travel time and energy under headwinds ($\hat{d} \cdot w < 0$) and reduces them under tailwinds ($\hat{d} \cdot w > 0$) for both outbound and return-to-base legs.
