"""Enfoque de la fórmula: la refinería en dos etapas unidas por el estado del tanque.

Etapa 1 (operación): crudos, temperaturas de corte, CDU del crudo C, severidad del HDS.
                     Determina el ESTADO DEL TANQUE antes del HDS: masa M, azufre total S = M·s,
                     cetano total C = M·c (sumas por crudo, sin divisiones).
Etapa 2 (reparto):   HDS + reparto Premium/Standard/hidrocraqueador + importación.
                     Su valor es una FÓRMULA CERRADA del estado del tanque: W(M, S, C, z).

    margen(plan) = parte_crudos(plan) + W(M, S, C, z)

Comprobado contra el LP de refinery.complete_plan en los 2.048 modos de `intermediate`
(error 1e-11 kEUR). Uso:

    from formula import Formula
    f = Formula("intermediate")
    margen, factible = f.margin(plan)        # plan: refinery.Plan (crudos, alfas, cdu, hds_severity)
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import refinery as R  # noqa: E402


class Formula:
    def __init__(self, level="intermediate"):
        self.inst = R.load_instance(level)
        P = self.inst["products"]
        self.PR, self.SD = P["premium_diesel"], P["standard_diesel"]
        self.IMP = self.inst["import_component"]
        self.HC = self.inst["prices"]["hydrocracker_feed_netback_eur_t"]
        self.HDS_CAP = self.inst.get("hds", {}).get("capacity_kt")

    # ---------------------------------------------------------------- etapa 2
    def V(self, M, s, c):
        """Beneficio del reparto (kEUR) sobre mandar todo el tanque al hidrocraqueador.

        M: masa del tanque tras el HDS (kt) · s: azufre (%) · c: cetano.
        Importación al tope (dominancia: +5 €/t y mejora las specs del Premium).
        Premium = mín(ventas, M, límite de azufre, límite de cetano); Standard = resto si cumple.
        """
        PR, SD, IMP = self.PR, self.SD, self.IMP
        I = IMP["availability_kt"]
        caps = [PR["max_sales_kt"] - I, M]
        if s > PR["sulphur_max_pct"]:
            caps.append(I * (PR["sulphur_max_pct"] - IMP["sulphur_pct"]) / (s - PR["sulphur_max_pct"]))
        if c < PR["cetane_min"]:
            caps.append(I * (IMP["cetane"] - PR["cetane_min"]) / (PR["cetane_min"] - c))
        prem = max(0.0, min(caps))
        std_ok = (s <= SD["sulphur_max_pct"] + 1e-12) and (c >= SD["cetane_min"] - 1e-12)
        std = min(M - prem, SD["max_sales_kt"]) if std_ok else 0.0
        return ((PR["price_eur_t"] - self.HC) * prem + (SD["price_eur_t"] - self.HC) * std
                + (PR["price_eur_t"] - IMP["price_eur_t"]) * I)

    def W(self, M, S, C, z):
        """Valor de todo lo que pasa desde el tanque (HDS + reparto + hidrocraqueador). -> (kEUR, factible)."""
        if M <= 0:
            return self.V(0, 0, 0), True
        s_in, c = S / M, C / M
        if z is None:
            Mp, s_out, cost = M, s_in, 0.0
        else:
            if self.HDS_CAP is None or M > self.HDS_CAP + 1e-9:
                return -1e9, False
            s_out, eta = R.hds_outlet(s_in, M / self.HDS_CAP, z)
            Mp, cost = eta * M, M * R.hds_cost_eur_t(self.inst, z)
        return self.HC * Mp - cost + self.V(Mp, s_out, c), True

    # ---------------------------------------------------------------- etapa 1
    def pool_state(self, plan):
        """(M, S, C, parte_crudos, cdu_ok) del plan, con el tanque ANTES del HDS."""
        pre = R.evaluate(self.inst, R.Plan(crude_kt=plan.crude_kt, alpha=plan.alpha, cdu=plan.cdu))
        M = pre.streams["pool_kt"]
        cdu_ok = not any(k.startswith(("cdu", "availability", "alpha")) for k in pre.violations)
        return (M, M * pre.streams["pool_sulphur_pct"], M * pre.streams["pool_cetane"],
                pre.margin - self.HC * M, cdu_ok)

    def margin(self, plan):
        """Margen óptimo del plan de operación (etapa 1) con la etapa 2 resuelta por la fórmula."""
        M, S, C, crude_part, cdu_ok = self.pool_state(plan)
        w, ok = self.W(M, S, C, plan.hds_severity)
        return crude_part + w, bool(cdu_ok and ok)

    def margin_bits(self, bits):
        return self.margin(R.decode(self.inst, bits, mode="mixed_integer"))


if __name__ == "__main__":
    import numpy as np
    f = Formula("intermediate")
    n = R.num_qubits(f.inst, "mixed_integer")
    err, best = [], (-np.inf, None)
    for i in range(2 ** n):
        b = format(i, f"0{n}b")
        m, ok = f.margin_bits(b)
        _, lp = R.complete_plan(f.inst, b)
        assert ok == lp.feasible
        if ok:
            err.append(abs(m - lp.margin))
            best = max(best, (m, b))
    print(f"2.048 modos: misma factibilidad que el LP · error máximo {max(err):.1e} kEUR · óptimo {best[1]} = {best[0]:,.2f}")
