"""
app/tools/calculator.py

Financial calculator used by all 3 sub-agents.
All formulas are industry-standard and deterministic — no LLM involved.
"""

from __future__ import annotations

import json
import math
from typing import Any


class FinancialCalculator:
    """
    Supports:
    - monthly_payment        : loan/mortgage monthly payment
    - total_interest         : total interest over loan lifetime
    - compound_interest      : compound growth with optional contributions
    - savings_needed         : how much to save monthly to reach a goal
    - savings_projection     : how much savings grow over time
    - mortgage_payment       : alias for monthly_payment (with amortization)
    - car_loan               : car loan payment breakdown
    - debt_to_income         : DTI ratio calculation
    - loan_eligibility       : max loan based on income and DTI
    - apr_to_monthly         : convert APR to effective monthly rate
    - effective_rate         : effective annual rate from nominal
    - offset_mortgage        : savings from offset mortgage account
    - cd_ladder              : CD ladder strategy
    - emergency_fund         : recommended emergency fund size
    - rule_of_72             : years to double money
    """

    def compute(self, calculation_type: str, params: dict[str, Any]) -> str:
        handlers = {
            "monthly_payment": self._monthly_payment,
            "total_interest": self._total_interest,
            "compound_interest": self._compound_interest,
            "savings_needed": self._savings_needed,
            "savings_projection": self._savings_projection,
            "mortgage_payment": self._monthly_payment,
            "car_loan": self._car_loan,
            "debt_to_income": self._debt_to_income,
            "loan_eligibility": self._loan_eligibility,
            "apr_to_monthly": self._apr_to_monthly,
            "effective_rate": self._effective_rate,
            "offset_mortgage": self._offset_mortgage,
            "cd_ladder": self._cd_ladder,
            "emergency_fund": self._emergency_fund,
            "rule_of_72": self._rule_of_72,
        }
        handler = handlers.get(calculation_type)
        if not handler:
            return json.dumps({"error": f"Unknown calculation: {calculation_type}"})
        try:
            result = handler(params)
            return json.dumps(result, indent=2)
        except (KeyError, ZeroDivisionError, ValueError) as e:
            return json.dumps({"error": str(e), "calculation": calculation_type})

    # ── Loan / Mortgage ───────────────────────────────────────────────────────

    def _monthly_payment(self, p: dict) -> dict:
        """Standard amortisation formula."""
        principal = float(p["principal"])
        annual_rate = float(p["annual_rate"])   # e.g. 0.05 for 5%
        years = float(p["years"])
        r = annual_rate / 12
        n = years * 12
        if r == 0:
            payment = principal / n
        else:
            payment = principal * r * (1 + r) ** n / ((1 + r) ** n - 1)
        total_paid = payment * n
        total_interest = total_paid - principal
        return {
            "monthly_payment": round(payment, 2),
            "total_paid": round(total_paid, 2),
            "total_interest": round(total_interest, 2),
            "n_payments": int(n),
        }

    def _total_interest(self, p: dict) -> dict:
        result = self._monthly_payment(p)
        return {"total_interest": result["total_interest"]}

    def _car_loan(self, p: dict) -> dict:
        result = self._monthly_payment(p)
        price = float(p.get("car_price", p.get("principal", 0)))
        down = float(p.get("down_payment", 0))
        result["car_price"] = price
        result["down_payment"] = down
        result["loan_amount"] = price - down
        return result

    # ── Savings ───────────────────────────────────────────────────────────────

    def _compound_interest(self, p: dict) -> dict:
        principal = float(p["principal"])
        annual_rate = float(p["annual_rate"])
        years = float(p["years"])
        freq_map = {"daily": 365, "monthly": 12, "quarterly": 4, "annually": 1}
        n = freq_map.get(p.get("compounding", "monthly"), 12)
        monthly_contrib = float(p.get("monthly_contribution", 0))

        # Future value of principal
        fv_principal = principal * (1 + annual_rate / n) ** (n * years)

        # Future value of recurring contributions (monthly → adjust for compounding freq)
        r_per_period = annual_rate / n
        total_periods = n * years
        if monthly_contrib > 0 and r_per_period > 0:
            # Convert monthly contribution to per-compounding-period contribution
            contrib_per_period = monthly_contrib * (12 / n)
            fv_contributions = contrib_per_period * ((1 + r_per_period) ** total_periods - 1) / r_per_period
        else:
            fv_contributions = monthly_contrib * 12 * years

        total = fv_principal + fv_contributions
        total_contributed = principal + monthly_contrib * 12 * years
        interest_earned = total - total_contributed

        # Rule of 72
        years_to_double = 72 / (annual_rate * 100) if annual_rate > 0 else float("inf")

        return {
            "future_value": round(total, 2),
            "principal": round(principal, 2),
            "total_contributions": round(monthly_contrib * 12 * years, 2),
            "interest_earned": round(interest_earned, 2),
            "years_to_double": round(years_to_double, 1),
            "compounding_frequency": p.get("compounding", "monthly"),
        }

    def _savings_needed(self, p: dict) -> dict:
        """Monthly savings needed to reach a goal."""
        goal = float(p["goal"])
        years = float(p["years"])
        annual_rate = float(p.get("annual_rate", 0.04))
        current_savings = float(p.get("current_savings", 0))

        r = annual_rate / 12
        n = years * 12
        # Remaining amount needed after current savings grow
        fv_current = current_savings * (1 + r) ** n
        remaining = goal - fv_current
        if remaining <= 0:
            return {"monthly_savings_needed": 0, "note": "Current savings already sufficient"}

        if r == 0:
            monthly = remaining / n
        else:
            monthly = remaining * r / ((1 + r) ** n - 1)

        return {
            "goal": goal,
            "timeline_years": years,
            "monthly_savings_needed": round(monthly, 2),
            "current_savings": current_savings,
            "projected_from_current": round(fv_current, 2),
        }

    def _savings_projection(self, p: dict) -> dict:
        p_copy = {**p, "monthly_contribution": p.get("monthly_contribution", p.get("monthly_savings", 0))}
        return self._compound_interest(p_copy)

    # ── Ratios & Eligibility ──────────────────────────────────────────────────

    def _debt_to_income(self, p: dict) -> dict:
        monthly_debt = float(p["monthly_debt_payments"])
        gross_monthly_income = float(p["gross_monthly_income"])
        dti = monthly_debt / gross_monthly_income * 100
        assessment = (
            "Excellent (< 20%)" if dti < 20
            else "Good (20-35%)" if dti < 35
            else "Caution (35-43%)" if dti < 43
            else "High risk (> 43%) — most banks won't lend"
        )
        return {
            "dti_ratio_percent": round(dti, 1),
            "assessment": assessment,
            "max_recommended_dti": "43%",
        }

    def _loan_eligibility(self, p: dict) -> dict:
        gross_monthly = float(p["gross_monthly_income"])
        existing_debt = float(p.get("existing_monthly_debt", 0))
        max_dti = float(p.get("max_dti", 0.43))
        annual_rate = float(p.get("annual_rate", 0.06))
        years = float(p.get("years", 25))

        max_payment = gross_monthly * max_dti - existing_debt
        r = annual_rate / 12
        n = years * 12
        if max_payment <= 0:
            return {"max_loan": 0, "note": "Existing debt too high for additional loans"}

        max_loan = max_payment * ((1 + r) ** n - 1) / (r * (1 + r) ** n)
        return {
            "max_loan_amount": round(max_loan, 0),
            "max_monthly_payment": round(max_payment, 2),
            "based_on_dti": f"{max_dti * 100:.0f}%",
        }

    # ── Rate conversions ──────────────────────────────────────────────────────

    def _apr_to_monthly(self, p: dict) -> dict:
        apr = float(p["apr"])
        monthly_rate = (1 + apr) ** (1 / 12) - 1
        return {
            "apr": f"{apr * 100:.2f}%",
            "monthly_rate": f"{monthly_rate * 100:.4f}%",
            "daily_rate": f"{((1 + apr) ** (1 / 365) - 1) * 100:.5f}%",
        }

    def _effective_rate(self, p: dict) -> dict:
        nominal = float(p["nominal_rate"])
        n = int(p.get("compounding_periods", 12))
        ear = (1 + nominal / n) ** n - 1
        return {
            "nominal_rate": f"{nominal * 100:.2f}%",
            "effective_annual_rate": f"{ear * 100:.4f}%",
            "compounding_periods": n,
        }

    # ── Wealth strategies ─────────────────────────────────────────────────────

    def _offset_mortgage(self, p: dict) -> dict:
        balance = float(p["mortgage_balance"])
        rate = float(p["mortgage_rate"])
        offset = float(p["offset_savings"])
        years = float(p["years_remaining"])

        effective_balance = max(0, balance - offset)
        interest_without = balance * rate * years
        interest_with = effective_balance * rate * years  # simplified
        saving = interest_without - interest_with

        return {
            "annual_interest_saved": round(saving / years, 2),
            "total_interest_saved_over_term": round(saving, 2),
            "effective_mortgage_rate_on_savings": f"{rate * 100:.2f}% (tax-free equivalent)",
            "note": "Offset account interest saving is typically tax-free — highly tax-efficient",
        }

    def _cd_ladder(self, p: dict) -> dict:
        total = float(p["total_amount"])
        rungs = int(p.get("num_rungs", 5))
        rates = p.get("rates", [0.04, 0.042, 0.044, 0.046, 0.048])  # default example rates
        amount_per_rung = total / rungs
        ladder = []
        for i in range(rungs):
            rate = rates[i] if i < len(rates) else rates[-1]
            term_months = (i + 1) * 12
            interest = amount_per_rung * rate * (i + 1)
            ladder.append({
                "rung": i + 1,
                "term": f"{i + 1} year(s)",
                "amount": round(amount_per_rung, 2),
                "rate": f"{rate * 100:.1f}%",
                "maturity_value": round(amount_per_rung + interest, 2),
                "interest_earned": round(interest, 2),
            })
        total_interest = sum(r["interest_earned"] for r in ladder)
        return {
            "ladder": ladder,
            "total_invested": round(total, 2),
            "total_interest_earned": round(total_interest, 2),
            "strategy": "Reinvest each rung into a new longest-term CD on maturity",
        }

    def _emergency_fund(self, p: dict) -> dict:
        monthly_expenses = float(p["monthly_expenses"])
        job_stability = p.get("job_stability", "medium")  # low, medium, high
        months = {"high": 3, "medium": 6, "low": 9}.get(job_stability, 6)
        return {
            "recommended_fund": round(monthly_expenses * months, 2),
            "months_coverage": months,
            "rationale": f"{'3' if months == 3 else '6' if months == 6 else '9'} months for {'stable' if months == 3 else 'typical' if months == 6 else 'variable'} income",
        }

    def _rule_of_72(self, p: dict) -> dict:
        rate = float(p["annual_rate"])
        if rate <= 0:
            return {"error": "Rate must be positive"}
        years = 72 / (rate * 100)
        return {
            "annual_rate": f"{rate * 100:.1f}%",
            "years_to_double": round(years, 1),
            "formula": "72 ÷ interest_rate = years to double",
        }
