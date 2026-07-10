"""Seed the database with sample HCPs and a couple of demo interactions.

Run once from the backend/ directory:   python -m app.seed
Safe to re-run: it no-ops if HCPs already exist.
"""
from datetime import date, timedelta

from .database import SessionLocal, init_db
from .models import HCP, Interaction

HCPS = [
    dict(name="Dr. Meera Nair", specialty="Cardiology", institution="Apollo Hospital",
         location="Bengaluru", email="meera.nair@apollo.in", phone="+91 98450 11223", segment="A",
         notes="Key opinion leader in interventional cardiology. Prefers data-led conversations."),
    dict(name="Dr. Rajesh Iyer", specialty="Endocrinology", institution="Fortis Hospital",
         location="Mumbai", email="rajesh.iyer@fortis.in", phone="+91 98200 44556", segment="A",
         notes="High-volume diabetes practice. Interested in once-daily formulations."),
    dict(name="Dr. Ananya Gupta", specialty="Oncology", institution="AIIMS",
         location="New Delhi", email="ananya.gupta@aiims.edu", phone="+91 99100 77889", segment="B",
         notes="Runs clinical trials; values peer-reviewed evidence."),
    dict(name="Dr. Vikram Reddy", specialty="Neurology", institution="KIMS Hospital",
         location="Hyderabad", email="vikram.reddy@kims.in", phone="+91 90000 33221", segment="B",
         notes="Early adopter for migraine therapies."),
    dict(name="Dr. Priya Menon", specialty="Pediatrics", institution="Rainbow Children's Hospital",
         location="Chennai", email="priya.menon@rainbow.in", phone="+91 94440 55667", segment="C",
         notes="Cautious prescriber; asks detailed safety questions."),
    dict(name="Dr. Sanjay Kulkarni", specialty="Pulmonology", institution="Ruby Hall Clinic",
         location="Pune", email="sanjay.kulkarni@rubyhall.in", phone="+91 98220 99001", segment="B",
         notes="Focus on COPD and asthma; busy OPD, best reached by call."),
]


def run() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(HCP).count() > 0:
            print("HCPs already present — skipping seed.")
            return

        hcps = [HCP(**data) for data in HCPS]
        db.add_all(hcps)
        db.commit()
        for h in hcps:
            db.refresh(h)

        # A couple of pre-filled interactions so the UI has history on first run
        # (these are static — no LLM key required to see the app working).
        demos = [
            Interaction(
                hcp_id=hcps[0].id,
                interaction_type="VISIT",
                interaction_date=date.today() - timedelta(days=3),
                raw_notes="Met Dr. Nair at Apollo. Walked through the phase-III efficacy "
                "data for Cardiozen. She was impressed by the 24% CV risk reduction and "
                "asked for the dosing card. Left 5 sample packs. Wants a follow-up with the MSL.",
                summary="Presented Cardiozen phase-III efficacy data to Dr. Nair, who "
                "responded positively to the 24% cardiovascular risk reduction and requested "
                "the dosing card. Five sample packs were provided.",
                key_topics=["efficacy data", "dosing guidance", "CV risk reduction"],
                products_discussed=["Cardiozen"],
                samples_distributed=[{"product": "Cardiozen", "quantity": 5}],
                sentiment="POSITIVE",
                outcome="Arrange an MSL follow-up and share dosing card.",
                follow_up_needed=True,
                follow_up_date=date.today() + timedelta(days=4),
            ),
            Interaction(
                hcp_id=hcps[1].id,
                interaction_type="CALL",
                interaction_date=date.today() - timedelta(days=1),
                raw_notes="Quick call with Dr. Iyer about Glucobalance once-daily. He is "
                "comparing it against his current second-line option and wants pricing.",
                summary="Discussed Glucobalance once-daily dosing with Dr. Iyer, who is "
                "evaluating it against his current second-line therapy and requested pricing.",
                key_topics=["once-daily dosing", "pricing", "formulary comparison"],
                products_discussed=["Glucobalance"],
                samples_distributed=[],
                sentiment="NEUTRAL",
                outcome="Send pricing sheet and formulary comparison.",
                follow_up_needed=True,
                follow_up_date=date.today() + timedelta(days=2),
            ),
        ]
        db.add_all(demos)
        db.commit()
        print(f"Seeded {len(hcps)} HCPs and {len(demos)} demo interactions.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
