import json
from typing import List
from models import DrugEntry, PatientProfile, InteractionResult

with open("drug_db.json") as f:
    drug_db = json.load(f)

def check_drug_interactions(drugs: List[DrugEntry], patient: PatientProfile) -> List[InteractionResult]:
    results: List[InteractionResult] = []

    for i in range(len(drugs)):
        for j in range(i + 1, len(drugs)):
            d1 = drugs[i].name
            d2 = drugs[j].name

            interaction_data = drug_db.get(d1, {}).get("interactions", {}).get(d2) \
                               or drug_db.get(d2, {}).get("interactions", {}).get(d1)

            if interaction_data:
                results.append(InteractionResult(
                    drug1=d1,
                    drug2=d2,
                    severity=interaction_data["severity"],
                    description=interaction_data["description"],
                    recommendation=interaction_data["recommendation"],
                    symptoms=interaction_data.get("symptoms", [])
                ))
            else:
                results.append(InteractionResult(
                    drug1=d1,
                    drug2=d2,
                    severity="safe",
                    description="No known significant interactions.",
                    recommendation="Safe to use together as prescribed.",
                    symptoms=[]
                ))

    return results
