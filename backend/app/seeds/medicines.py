"""Sample medicines, so the Rx picker has something to show on day one.

These are dummy entries - common generics for a maternity + general OPD - and
the clinic is expected to edit, remove and add to them from the Medicines
screen. `python -m app.cli seed` inserts them only when the medicines table has
never had a row, so a sample the doctor removes is never put back.
"""

from __future__ import annotations

# (name, generic name, dosage form, strength)
SAMPLE_MEDICINES: list[tuple[str, str | None, str, str | None]] = [
    # pain / fever
    ("Paracetamol", "Paracetamol", "Tablet", "500 mg"),
    ("Paracetamol", "Paracetamol", "Tablet", "650 mg"),
    ("Paracetamol", "Paracetamol", "Syrup", "250 mg/5 ml"),
    ("Ibuprofen", "Ibuprofen", "Tablet", "400 mg"),
    ("Diclofenac", "Diclofenac sodium", "Tablet", "50 mg"),
    ("Diclofenac", "Diclofenac sodium", "Injection", "75 mg/3 ml"),
    ("Aceclofenac + Paracetamol", "Aceclofenac + Paracetamol", "Tablet", "100/325 mg"),
    ("Mefenamic acid", "Mefenamic acid", "Tablet", "500 mg"),
    ("Drotaverine", "Drotaverine", "Tablet", "40 mg"),
    ("Dicyclomine", "Dicyclomine", "Tablet", "10 mg"),
    # antibiotics
    ("Amoxicillin", "Amoxicillin", "Capsule", "500 mg"),
    ("Amoxicillin + Clavulanic acid", "Co-amoxiclav", "Tablet", "625 mg"),
    ("Azithromycin", "Azithromycin", "Tablet", "500 mg"),
    ("Cefixime", "Cefixime", "Tablet", "200 mg"),
    ("Ciprofloxacin", "Ciprofloxacin", "Tablet", "500 mg"),
    ("Metronidazole", "Metronidazole", "Tablet", "400 mg"),
    ("Doxycycline", "Doxycycline", "Capsule", "100 mg"),
    ("Ceftriaxone", "Ceftriaxone", "Injection", "1 g"),
    ("Albendazole", "Albendazole", "Tablet", "400 mg"),
    # stomach
    ("Pantoprazole", "Pantoprazole", "Tablet", "40 mg"),
    ("Omeprazole", "Omeprazole", "Capsule", "20 mg"),
    ("Domperidone", "Domperidone", "Tablet", "10 mg"),
    ("Ondansetron", "Ondansetron", "Tablet", "4 mg"),
    ("Ondansetron", "Ondansetron", "Injection", "2 mg/ml"),
    ("Oral rehydration salts", "ORS", "Sachet", None),
    ("Lactulose", "Lactulose", "Syrup", "10 g/15 ml"),
    # allergy / cough
    ("Cetirizine", "Cetirizine", "Tablet", "10 mg"),
    ("Levocetirizine", "Levocetirizine", "Tablet", "5 mg"),
    ("Montelukast + Levocetirizine", "Montelukast + Levocetirizine", "Tablet", "10/5 mg"),
    ("Ambroxol", "Ambroxol", "Syrup", "30 mg/5 ml"),
    # pregnancy / gynaecology
    ("Ferrous sulphate + Folic acid", "Iron + Folic acid", "Tablet", "100 mg/0.5 mg"),
    ("Folic acid", "Folic acid", "Tablet", "5 mg"),
    ("Calcium carbonate + Vitamin D3", "Calcium + Vitamin D3", "Tablet", "500 mg/250 IU"),
    ("Progesterone (micronised)", "Progesterone", "Capsule", "200 mg"),
    ("Dydrogesterone", "Dydrogesterone", "Tablet", "10 mg"),
    ("Misoprostol", "Misoprostol", "Tablet", "200 mcg"),
    ("Tranexamic acid", "Tranexamic acid", "Tablet", "500 mg"),
    ("Oxytocin", "Oxytocin", "Injection", "5 IU/ml"),
    ("Iron sucrose", "Iron sucrose", "Injection", "100 mg/5 ml"),
    ("Labetalol", "Labetalol", "Tablet", "100 mg"),
    ("Methyldopa", "Methyldopa", "Tablet", "250 mg"),
    ("Clotrimazole", "Clotrimazole", "Cream", "1%"),
    # chronic / general
    ("Metformin", "Metformin", "Tablet", "500 mg"),
    ("Amlodipine", "Amlodipine", "Tablet", "5 mg"),
    ("Multivitamin", "Multivitamin", "Capsule", None),
    ("Vitamin B-complex", "Vitamin B-complex", "Capsule", None),
    ("Povidone-iodine", "Povidone-iodine", "Ointment", "5%"),
    # IV fluids
    ("Ringer lactate", "Ringer lactate", "IV fluid", "500 ml"),
    ("Normal saline", "Sodium chloride 0.9%", "IV fluid", "500 ml"),
    ("Dextrose", "Dextrose 5%", "IV fluid", "500 ml"),
]
