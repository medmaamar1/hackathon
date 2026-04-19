"""
scripts/seed_knowledge.py

Seeds the ChromaDB knowledge base with core banking content.
Run once: python scripts/seed_knowledge.py

Covers the 3 pillars:
1. Banking terminology & document explanations
2. Financial planning fundamentals
3. Wealth strategies
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.rag.ingestion import DocumentIngester

KNOWLEDGE_BASE = [
    # ── PILLAR 1: BANKING TERMS ───────────────────────────────────────────────
    {
        "source": "banking_glossary",
        "text": """APR (Annual Percentage Rate): The true yearly cost of borrowing money, 
expressed as a percentage. Unlike the nominal interest rate, APR includes fees 
and other charges. For example, a loan with 10% interest but 2% origination fee 
has an APR higher than 10%. Always compare APRs when shopping for loans.

AER (Annual Equivalent Rate): Used for savings accounts. Shows what interest 
you'd earn over a year if interest is compounded. A savings account paying 5% 
monthly compounding has AER of 5.12%. Always use AER to compare savings products.

EURIBOR / LIBOR: Benchmark interbank lending rates used to set variable mortgage rates. 
If your mortgage is 'EURIBOR + 2%', and EURIBOR rises from 1% to 3%, your rate jumps 
from 3% to 5%. This affects your monthly payment directly.""",
        "category": "explain",
    },
    {
        "source": "banking_glossary",
        "text": """Amortisation: The process of paying off a loan through regular payments 
over time. Early payments are mostly interest; later payments are mostly principal. 
On a 25-year mortgage, you may pay 80% interest in the first year and only 20% principal.
This is why overpaying early saves disproportionately more interest.

Collateral: An asset pledged to secure a loan. For mortgages, the house is collateral. 
If you default, the bank can seize and sell it. Understanding what you're pledging 
is critical before signing any secured loan.

Debt-to-Income Ratio (DTI): Your monthly debt payments divided by your gross monthly income.
If you earn €3,000/month and pay €900 in debts, your DTI is 30%. Most banks require 
DTI below 43% to approve a mortgage. Below 36% is considered healthy.""",
        "category": "explain",
    },
    {
        "source": "loan_document_guide",
        "text": """What to check in a loan contract before signing:
1. Effective interest rate (not just nominal) — ask for the APR in writing
2. Early repayment penalty — some banks charge 1-3% of outstanding balance
3. Variable vs fixed rate — if variable, ask for worst-case scenario calculation
4. Payment holiday clauses — can you pause payments if you lose your job?
5. Cross-default clause — defaulting on one bank product triggers default on all
6. Insurance requirements — are you forced to buy overpriced bank insurance?
7. Fee schedule — processing fees, annual fees, late payment fees
8. Guarantor requirements — who is liable if you cannot pay?

Hidden fee warning: 'Processing fee', 'file management fee', 'insurance admin fee'
are often negotiable or waivable — always ask.""",
        "category": "explain",
    },
    {
        "source": "credit_card_guide",
        "text": """Credit card terms decoded:
- Minimum payment trap: Paying only the minimum on a €5,000 balance at 20% APR 
  takes 27 years to clear and costs €8,000 in interest. Always pay in full.
- Grace period: Usually 20-55 days interest-free if you pay the full balance. 
  Miss one full payment and interest accrues from the purchase date.
- Cash advance: Using your credit card at ATM charges instant interest (no grace period), 
  typically at higher rate (25-30%). Avoid entirely.
- Balance transfer: Moving debt to a 0% introductory card can save significant interest 
  — but watch the transfer fee (usually 1-3%) and the post-intro rate.""",
        "category": "explain",
    },

    # ── PILLAR 2: FINANCIAL PLANNING ──────────────────────────────────────────
    {
        "source": "home_buying_guide",
        "text": """Complete guide to buying your first home:

Step 1 — Know your numbers:
- Down payment: minimum 10-20% of property price (20% avoids PMI/insurance)
- Closing costs: typically 2-5% of loan amount (notary, taxes, registration)
- Emergency reserve: keep 3 months expenses untouched after purchase
- Total budget = down payment + closing costs + moving + 6-month reserve

Step 2 — Prepare your application (12 months before buying):
- Credit score: aim for 720+ for best rates (720 vs 620 can save €50,000+ in interest)
- Reduce all non-mortgage debt to below 10% credit utilization
- Do NOT open new credit accounts (hard inquiries hurt score)
- Save bank statements showing consistent income

Step 3 — Understand the mortgage:
- Fixed vs variable: fixed = certainty; variable = risk but often lower rate
- Loan term: 20 vs 30 years — 30yr has lower monthly payment but far more total interest
- Overpayment: €100/month extra on a 30yr mortgage can cut 5 years off the loan

Step 4 — What banks actually look at:
- Income stability (employed 2+ years preferred)
- DTI ratio (keep below 36%)
- Credit history length (7+ years positive history ideal)""",
        "category": "plan",
    },
    {
        "source": "car_buying_guide",
        "text": """Car loan strategy:
- Total car cost (loan) should not exceed 20% of annual gross income
- Loan term: max 60 months (5 years). Longer terms mean you owe more than car's value
- Down payment: 20% minimum to avoid being 'underwater' (owing more than car is worth)
- GAP insurance: if car is totalled, regular insurance pays market value not loan balance — 
  GAP covers the difference. Worth it on new cars with long loans.
- Dealership financing vs bank: always get bank pre-approval first, then negotiate with dealer
- True monthly cost = payment + insurance + fuel + maintenance. Budget all four.""",
        "category": "plan",
    },

    # ── PILLAR 3: WEALTH STRATEGIES ────────────────────────────────────────────
    {
        "source": "wealth_strategies",
        "text": """Wealth Strategy 1: Offset Mortgage Account

How it works: Instead of keeping savings in a separate savings account, you hold them 
in an account 'offset' against your mortgage balance. If your mortgage is €200,000 
and you have €30,000 in offset savings, you only pay interest on €170,000.

The gain: Your mortgage rate (say 4%) is effectively your savings rate — tax-free.
If your savings account pays 3% taxable and your mortgage is 4%, the offset is better.

The catch: Offset accounts are not available at all banks. Ask specifically.
You don't earn interest on savings but you 'save' mortgage interest instead.

Realistic example: €50,000 offset against €250,000 mortgage at 4% saves 
€2,000/year in interest — equivalent to a 4% tax-free savings rate.""",
        "category": "wealth",
    },
    {
        "source": "wealth_strategies",
        "text": """Wealth Strategy 2: CD / Term Deposit Laddering

How it works: Instead of putting all savings in one term deposit, split into 
multiple deposits with staggered maturity dates (3 months, 6 months, 1 year, 2 years, 3 years).

Why: When a rung matures, reinvest at current rates. You always have liquidity coming 
in regularly, and you capture rate rises without locking everything in long-term.

Example with €25,000:
€5,000 @ 3-month @ 4%  → matures Q1, reinvest at prevailing rate
€5,000 @ 6-month @ 4.2% → matures Q2
€5,000 @ 12-month @ 4.5% → matures end of year
€5,000 @ 24-month @ 4.8% → long-term base
€5,000 @ 36-month @ 5.0% → highest rate

After year 1, every quarter you have €5,000 maturing to reinvest.
Average rate beats a single 3-month deposit every time.""",
        "category": "wealth",
    },
    {
        "source": "wealth_strategies",
        "text": """Wealth Strategy 3: Using Debt as a Tool (Good Debt)

The concept wealthy people understand: not all debt is bad.

Good debt: low-interest debt used to acquire an asset that generates more return 
than the debt costs.

Example 1 — Mortgage as leverage: 
Buy a €200,000 property with €40,000 down (20%). 
If property rises 5%, you made €10,000 on a €40,000 investment = 25% return.
Your mortgage made you 5x leveraged. Banks literally give you leverage.

Example 2 — Arbitrage with current accounts:
Some banks offer 0% overdraft for the first €500 or a free credit card grace period 
of 55 days. Use the card for all expenses, keep your salary in a high-yield account 
for 50 extra days, then pay the card in full. 
Net gain: effectively 50 days of interest on your monthly spend — at no cost.

The catch: This only works if you NEVER miss a payment and NEVER pay interest.
Discipline is the entire strategy.""",
        "category": "wealth",
    },
    {
        "source": "wealth_strategies",
        "text": """Wealth Strategy 4: High-Yield Account Stacking

The problem: Most bank current accounts pay 0-0.5% on idle cash.
The solution: Keep minimum in current account, sweep excess to high-yield accounts.

Tiered approach (from most to least liquid):
1. Emergency fund (3-6 months): instant-access high-yield savings account (4-5% in 2025)
2. Medium-term (1-3 years): 12-month term deposit or government savings bonds
3. Long-term (3+ years): offset mortgage account or pension contributions (tax-advantaged)

Bank switching bonuses: In many countries, banks pay €100-€300 cash to switch.
Switching every 1-2 years compounds these bonuses. Requirements: set up direct debit, 
use debit card N times/month. Treat it as a side income.

Current account interest: Some banks offer 3-5% on current account balances up to 
a cap (e.g., €10,000). Stack two such accounts for double the return.""",
        "category": "wealth",
    },
    {
        "source": "compound_interest_guide",
        "text": """The Rule of 72 and Compound Interest — What banks don't explain loudly:

Rule of 72: Divide 72 by the interest rate to get years to double your money.
- 4% rate: 72/4 = 18 years to double
- 6% rate: 72/6 = 12 years
- 8% rate: 72/8 = 9 years

Daily vs monthly compounding on savings:
A €10,000 deposit at 5% over 10 years:
- Annually compounded: €16,289
- Monthly compounded: €16,470
- Daily compounded: €16,487
Difference is small at low rates but grows with amount and time.

The wealth insight: Compound interest punishes borrowers and rewards savers.
On your mortgage, every month you delay overpaying costs compound interest.
On your savings, every month you delay starting costs compound growth.

Start date matters more than amount: €100/month starting at 25 beats 
€200/month starting at 35 by the time you reach 65. Time > quantity.""",
        "category": "wealth",
    },
]


async def seed():
    ingester = DocumentIngester()
    total = 0
    for item in KNOWLEDGE_BASE:
        n = await ingester._process_text(
            item["text"],
            {"source": item["source"], "category": item["category"]},
        )
        total += n
        print(f"  ✓ {item['source']} ({item['category']}) → {n} chunks")
    print(f"\n✅ Seeded {total} chunks across {len(KNOWLEDGE_BASE)} documents")


if __name__ == "__main__":
    print("Seeding FinAgent knowledge base...")
    asyncio.run(seed())
