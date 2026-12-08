"""Label the researched cleanser candidates in the catalogue's format (DRAFT for
the team to confirm) and write them for the gap test.

Labels follow the app's docs/product-tagging-rules.md ("Cleanser": rinse-off, so only
sensitivity/redness, dehydration/compromised_barrier, and pore tags for BHA
cleansers). The "not suitable" phrases are worded so the matcher reads them the
way the expert intends (see notSuitableReason in matcher.ts).

    python3 -I scripts/reco_candidates.py
    deno run --env-file --allow-env --allow-read --allow-write scripts/reco_gaps.ts 20000 data/reco/candidates_labelled.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = {(r["brand"].lower(), r["name"].lower()): r for r in json.loads((ROOT / "data/reco/candidates_research.json").read_text())}

# One entry per product. "form" is what it really is; product_type is what the
# catalogue/matcher needs (see the "type_note" for every place they differ).
L = [
    dict(key=("aestura", "atobarrier365 cleansing milk"), brand="Aestura", name="Atobarrier365 Cleansing Milk",
         product_type="Cream Cleanser", type_note="Milk texture. The 'Cream cleanser' box slot only accepts product_type 'Cream Cleanser'.",
         gap="A", volume="200ml",
         key_ingredients=["ceramide_np", "ceramide", "cholesterol", "panthenol", "sodium_hyaluronate", "hyaluronic_acid"],
         active_ingredients=["Ceramide NP", "Cholesterol", "Panthenol", "Sodium Hyaluronate"],
         concern_tags=["dehydration", "compromised_barrier", "dryness", "tightness"], supportive=["sensitivity", "redness"],
         skin_type_tags=["dry", "normal", "combination", "sensitive"],
         best=["Dry Skin", "Dehydrated Skin", "Sensitive Skin", "Barrier-Impaired Skin"], general=["Normal Skin", "Combination Skin", "Acne-Prone Skin"],
         not_suitable=["Extremely Oily Skin Requiring Stronger Cleansing"],
         notes="Rinse-off; non-foaming milk, massage on dry or damp skin then rinse. Brand reports non-comedogenic test on acne-prone sensitive skin and removes light makeup/sunscreen. Fragrance-free, no essential oils, no exfoliating acids.",
         flags=[]),
    dict(key=("torriden", "dive-in cleansing milk"), brand="Torriden", name="DIVE-IN Cleansing Milk",
         product_type="Cream Cleanser", type_note="Milk texture (see Aestura note).", gap="A", volume="200ml",
         key_ingredients=["hyaluronic_acid", "panthenol", "allantoin", "peptides"],
         active_ingredients=["Hyaluronic Acid complex", "Panthenol", "Allantoin"],
         concern_tags=["dehydration", "dryness", "tightness"], supportive=["compromised_barrier", "sensitivity"],
         skin_type_tags=["dry", "normal", "combination", "sensitive"],
         best=["Dry Skin", "Dehydrated Skin", "Sensitive Skin"], general=["Normal Skin", "Combination Skin"],
         not_suitable=["Extremely Oily Skin Requiring Stronger Cleansing"],
         notes="Rinse-off milk; hydration-focused, no ceramides. Contains emollient esters (ethylhexyl palmitate, cetyl ethylhexanoate): low risk in a rinse-off, but watch very congestion-prone users. Shop brand.",
         flags=["Ingredient ORDER differs between YesStyle and INCIDecoder (same ingredients)."]),
    dict(key=("isntree", "yam root vegan milk cleanser"), brand="Isntree", name="Yam Root Vegan Milk Cleanser",
         product_type="Cream Cleanser", type_note="Milk texture (see Aestura note).", gap="A", volume="220ml",
         key_ingredients=["dioscorea_japonica_root_extract", "avena_sativa_kernel_extract"],
         active_ingredients=["Yam Root Extract", "Oat Extract"],
         concern_tags=["dryness", "dehydration", "tightness"], supportive=["sensitivity"],
         skin_type_tags=["dry", "normal", "sensitive"],
         best=["Dry Skin", "Sensitive Skin"], general=["Normal Skin", "Dehydrated Skin", "Combination Skin"],
         not_suitable=["Extremely Oily Skin Requiring Stronger Cleansing"],
         notes="Rinse-off creamy milk; sunflower seed oil second ingredient — comfortable for dry skin, may feel heavy on oily skin. No ceramides/panthenol, so not tagged for barrier repair. Shop brand.",
         flags=["INCIDecoder notes no preservative listed — ask the brand/supplier.", "Oil-rich: team to decide if it suits breakout-prone dry skin."]),
    dict(key=("jumiso", "d-panthenol barrier soothing cleansing milk"), brand="Jumiso", name="D-Panthenol Barrier Soothing Cleansing Milk",
         product_type="Cream Cleanser", type_note="Milk texture (see Aestura note).", gap="A", volume="300ml",
         key_ingredients=["panthenol", "ceramide_np", "ceramide", "guaiazulene", "chamomile", "enzyme_exfoliant"],
         active_ingredients=["Panthenol", "Ceramide complex", "Sodium Guaiazulene Sulfonate", "Chamomile Flower Water"],
         concern_tags=["compromised_barrier", "dehydration", "dryness"], supportive=["sensitivity", "redness"],
         skin_type_tags=["dry", "normal", "combination", "sensitive"],
         best=["Dry Skin", "Sensitive Skin", "Barrier-Impaired Skin"], general=["Normal Skin", "Combination Skin", "Dehydrated Skin"],
         not_suitable=["Papain-Intolerant Skin", "Chamomile-Allergic Skin"],
         notes="Rinse-off milk with ceramides and panthenol. Contains papain (enzyme) low in the list — mild, rinse-off. Base is chamomile flower water (allergy possible in Asteraceae-sensitive users). Not a brand in the current catalogue.",
         flags=["Papain = enzyme exfoliant: team to decide if acceptable for a 'daily basic' on reactive skin.", "Not a brand in the current catalogue (new supplier)."]),
    dict(key=("skin1004", "madagascar centella hyalu-cica gentle cleansing milk"), brand="SKIN1004", name="Madagascar Centella Hyalu-Cica Gentle Cleansing Milk",
         product_type="Cream Cleanser", type_note="Milk texture (see Aestura note).", gap="A", volume="200ml",
         key_ingredients=["centella_asiatica", "panthenol", "ectoin", "allantoin"],
         active_ingredients=["Centella Asiatica Extract", "Panthenol", "Ectoin"],
         concern_tags=["sensitivity", "redness", "dehydration"], supportive=["compromised_barrier", "dryness", "irritation"],
         skin_type_tags=["dry", "normal", "combination", "oily", "sensitive"],
         best=["Sensitive Skin", "Dry Skin", "Dehydrated Skin"], general=["Normal Skin", "Combination Skin", "Oily Skin"],
         not_suitable=["Rose-Allergic Skin"],
         notes="Rinse-off milk; centella + panthenol, mildly acidic. Contains rose flower water (hydrosol, not parfum) — trace fragrant compounds possible. Good price. Not a brand in the current catalogue.",
         flags=["Rose flower water: team to decide whether this counts as 'fragrance' for highly reactive skin.", "Not a brand in the current catalogue (new supplier)."]),
    dict(key=("aestura", "atobarrier365 cream cleanser"), brand="Aestura", name="Atobarrier365 Cream Cleanser",
         product_type="Foam Cleanser", type_note="Despite its name it lathers (creamy amino-acid foam), so it is a Foam Cleanser, not a Cream Cleanser.",
         gap="B (also A as fallback)", volume="200g",
         key_ingredients=["ceramide_np", "ceramide", "cholesterol", "panthenol", "sodium_hyaluronate"],
         active_ingredients=["Ceramide NP", "Cholesterol", "Panthenol"],
         concern_tags=["compromised_barrier", "dehydration", "sensitivity"], supportive=["dryness", "redness"],
         skin_type_tags=["dry", "normal", "combination", "oily", "sensitive"],
         best=["Sensitive Skin", "Barrier-Impaired Skin", "Dry Skin", "Dehydrated Skin"], general=["Normal Skin", "Combination Skin", "Oily Skin", "Acne-Prone Skin"],
         not_suitable=["Extremely Oily Skin Requiring Stronger Cleansing"],
         notes="Rinse-off mildly acidic amino-acid foam (glycinate/glutamate), sulfate-free, fragrance-free. Brand reports non-comedogenic test on acne-prone sensitive skin. Not a brand in the current catalogue.",
         flags=["Price weakly sourced (duty-free listing, no EU price found).", "Not a brand in the current catalogue (new supplier)."]),
    dict(key=("etude", "soonjung ph 6.5 whip cleanser"), brand="Etude", name="SoonJung pH 6.5 Whip Cleanser",
         product_type="Foam Cleanser", type_note="Whipped pump foam.", gap="B", volume="150ml",
         key_ingredients=["panthenol", "madecassoside", "green_tea"],
         active_ingredients=["Panthenol", "Madecassoside", "Green Tea Extract"],
         concern_tags=["sensitivity", "redness", "compromised_barrier"], supportive=["dehydration", "irritation"],
         skin_type_tags=["combination", "oily", "normal", "dry", "sensitive"],
         best=["Sensitive Skin", "Combination Skin", "Oily Skin", "Barrier-Impaired Skin"], general=["Normal Skin", "Dry Skin", "Acne-Prone Skin"],
         not_suitable=["Extremely Dry Skin"],
         notes="Rinse-off; very short, fragrance-free ingredient list with glucoside/glutamate surfactants and madecassoside. pH 6.5 (near-neutral, not low-pH). Not a brand in the current catalogue.",
         flags=["Two formula versions exist (one adds tocopherol).", "Not a brand in the current catalogue (new supplier)."]),
    dict(key=("pyunkang yul", "calming low ph foaming cleanser"), brand="Pyunkang Yul", name="Calming Low pH Foaming Cleanser",
         product_type="Foam Cleanser", type_note="Gel-to-foam.", gap="B", volume="150ml",
         key_ingredients=["centella_asiatica", "madecassoside", "hyaluronic_acid", "tea_tree_leaf_extract"],
         active_ingredients=["Centella Asiatica Extract", "Madecassoside", "Hyaluronic Acid complex"],
         concern_tags=["sensitivity", "redness"], supportive=["dehydration", "irritation"],
         skin_type_tags=["combination", "oily", "normal", "sensitive"],
         best=["Sensitive Skin", "Combination Skin", "Oily Skin"], general=["Normal Skin", "Acne-Prone Skin"],
         not_suitable=["Extremely Dry Skin", "Tea-Tree-Intolerant Skin"],
         notes="Rinse-off low-pH gel foam with five cica compounds. Contains tea tree LEAF extract and sage leaf extract (extracts, not essential oils). Uses disodium laureth sulfosuccinate (mild). Not a brand in the current catalogue.",
         flags=["Brand copy claims 'AHA for gentle exfoliation' but no exfoliating acid is listed (only citric acid) — ask the supplier before listing.", "Not a brand in the current catalogue (new supplier)."]),
    dict(key=("isntree", "green tea fresh cleanser"), brand="Isntree", name="Green Tea Fresh Cleanser",
         product_type="Gel Cleanser", type_note="", gap="B + C", volume="120ml",
         key_ingredients=["green_tea", "hyaluronic_acid", "sodium_hyaluronate"],
         active_ingredients=["Green Tea (leaf, powder, extract)", "Hyaluronic Acid complex"],
         concern_tags=["excess_sebum", "dehydration"], supportive=["sensitivity", "congested_pores"],
         skin_type_tags=["oily", "combination", "normal", "sensitive"],
         best=["Oily Skin", "Combination Skin", "Dehydrated Skin", "Sensitive Skin"], general=["Normal Skin", "Acne-Prone Skin"],
         not_suitable=["Extremely Dry Skin"],
         notes="Rinse-off low-irritant gel; amino-acid + amphoteric surfactants, four hyaluronic acids, no acids, no fragrance. Cleans oil without a tight feel. Shop brand.",
         flags=["Tagging rules allow excess_sebum on cleansers only for BHA cleansers — team to confirm or drop that tag."]),
    dict(key=("torriden", "dive-in low molecular hyaluronic acid cleansing foam"), brand="Torriden", name="DIVE-IN Low Molecular Hyaluronic Acid Cleansing Foam",
         product_type="Foam Cleanser", type_note="", gap="B + C (C: foam, so a fallback)", volume="150ml",
         key_ingredients=["hyaluronic_acid", "sodium_hyaluronate", "panthenol", "allantoin"],
         active_ingredients=["Hyaluronic Acid complex", "Panthenol", "Allantoin"],
         concern_tags=["dehydration", "compromised_barrier"], supportive=["sensitivity", "tightness"],
         skin_type_tags=["combination", "oily", "normal", "dry", "sensitive"],
         best=["Dehydrated Skin", "Sensitive Skin", "Combination Skin", "Oily Skin"], general=["Normal Skin", "Dry Skin", "Acne-Prone Skin"],
         not_suitable=["Extremely Dry Skin"],
         notes="Rinse-off pH-balanced amino-acid foam (glycinate/glutamate) with eight hyaluronic acids. Contains witch hazel extract (mildly astringent). Shop brand.",
         flags=["Witch hazel extract: usually fine, but some reactive users dislike it."]),
    dict(key=("celimax", "dual barrier mild gel cleanser"), brand="Celimax", name="Dual Barrier Mild Gel Cleanser",
         product_type="Gel Cleanser", type_note="", gap="C", volume="200ml",
         key_ingredients=["ceramide_np", "ceramide", "cholesterol", "phytosphingosine", "strong_vitamin_c"],
         active_ingredients=["Ceramide complex (5)", "Phytosphingosine", "Cholesterol"],
         concern_tags=["compromised_barrier", "dehydration"], supportive=["dryness", "sensitivity"],
         skin_type_tags=["combination", "oily", "normal", "dry"],
         best=["Dehydrated Skin", "Barrier-Impaired Skin", "Combination Skin"], general=["Oily Skin", "Normal Skin", "Dry Skin", "Acne-Prone Skin"],
         not_suitable=["Highly Reactive Skin"],
         notes="Rinse-off low-pH gel with five ceramides. Lists ascorbic acid low in the formula — tagged strong_vitamin_c (conservative), so the rules keep it away from highly reactive skin. Shop brand.",
         flags=["TWO formula versions exist (one with disodium laureth sulfosuccinate) — confirm which one the supplier ships.", "Out of stock at YesStyle when checked.", "Ascorbic acid tagged conservatively as strong_vitamin_c — team to confirm."]),
    dict(key=("round lab", "soybean panthenol cleanser"), brand="Round Lab", name="Soybean Panthenol Cleanser",
         product_type="Foam Cleanser", type_note="Creamy low-pH foam.", gap="B (also A as fallback)", volume="150ml",
         key_ingredients=["panthenol", "ceramide_np", "ceramide", "cholesterol", "soybean_extract"],
         active_ingredients=["Panthenol", "Soybean Extract", "Ceramide NP"],
         concern_tags=["dehydration", "compromised_barrier", "dryness"], supportive=["sensitivity", "tightness"],
         skin_type_tags=["dry", "normal", "combination", "sensitive"],
         best=["Dry Skin", "Dehydrated Skin", "Sensitive Skin"], general=["Normal Skin", "Combination Skin"],
         not_suitable=["Extremely Oily Skin Requiring Stronger Cleansing"],
         notes="Rinse-off creamy foam (sodium cocoyl isethionate), pH ~5.5, panthenol + ceramide NP, fragrance-free. Shop brand.",
         flags=["Ingredient list verified on INCIDecoder only — check against the supplier's label."]),
]


# Rough conversion for the test only (the matcher prefers cheaper products); real shop prices come from the team.
FX = {"EUR": 1.0, "GBP": 1.17, "USD": 0.91}


def slug(s: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-").replace("--", "-")


def main() -> None:
    rows, review = [], []
    for x in L:
        r = RES[x["key"]]
        pid = f"candidate-{slug(x['brand'] + ' ' + x['name'])}"
        price = r["price"]
        rows.append({
            "id": pid, "name": x["name"], "brand": x["brand"], "product_type": x["product_type"],
            "price": round(float(price["amount"]) * FX[price["currency"]], 2), "in_stock": True,
            "concern_tags": x["concern_tags"], "supportive_concern_tags": x["supportive"],
            "key_ingredients": x["key_ingredients"], "skin_types_best": x["best"], "skin_types_general": x["general"],
            "skin_types_not_suitable": x["not_suitable"], "concerns_not_addressable": [
                "Active Inflammatory Acne", "Cystic/Severe Acne", "Hyperpigmentation", "Deep Wrinkles", "Severe Pore Congestion"],
        })
        review.append({
            "gap": x["gap"], "brand": x["brand"], "name": x["name"], "real_form": r["form"], "proposed_product_type": x["product_type"],
            "type_note": x["type_note"], "size": x["volume"], "price_seen": f"{price['amount']} {price['currency']} — {price['where']}",
            "routine_step": "cleanser", "routine_roles": "second_cleanse",
            "key_ingredients": ", ".join(x["key_ingredients"]), "active_ingredients": ", ".join(x["active_ingredients"]),
            "concern_tags": ", ".join(x["concern_tags"]), "supportive_concern_tags": ", ".join(x["supportive"]),
            "skin_type_tags": ", ".join(x["skin_type_tags"]), "skin_types_best": ", ".join(x["best"]),
            "skin_types_general": ", ".join(x["general"]), "skin_types_not_suitable": ", ".join(x["not_suitable"]),
            "expert_notes": x["notes"], "OPEN QUESTIONS for the team": " | ".join(x["flags"]),
            "fragrance": r["contains"]["fragrance"], "essential_oils": ", ".join(r["contains"]["essential_oils"]) or "none",
            "exfoliating_acids": ", ".join(r["contains"]["exfoliating_acids"]) or "none",
            "ingredients (INCI)": r["inci"] if isinstance(r["inci"], str) else ", ".join(r["inci"]),
            "sources": " ; ".join(r["sources"]), "verification": r["confidence"],
        })
    (ROOT / "data/reco/candidates_labelled.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    (ROOT / "data/reco/candidates_review.json").write_text(json.dumps(review, ensure_ascii=False, indent=1))
    print(f"{len(rows)} candidates labelled")


if __name__ == "__main__":
    main()
