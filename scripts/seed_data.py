"""
Seed professors with bcrypt-hashed passwords.

Run from the backend/ directory:
    python scripts/seed_data.py

Requires: passlib[bcrypt] installed.
Default professor password: prof123
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import conn, cursor
from utils.auth import hash_password

PROFESSORS = [
    # DAI professors
    {
        "first_name": "Khalid",
        "last_name":  "Bensalem",
        "email":      "k.bensalem@bts.ma",
        "password":   "prof123",
        "department": "DAI",
        "specialty":  "Python & Machine Learning",
        "classes":    ["DAI1", "DAI2"],
    },
    {
        "first_name": "Fatima Zohra",
        "last_name":  "El Amrani",
        "email":      "fz.elamrani@bts.ma",
        "password":   "prof123",
        "department": "DAI",
        "specialty":  "Java & Object-Oriented Programming",
        "classes":    ["DAI1"],
    },
    {
        "first_name": "Hassan",
        "last_name":  "Iraqui",
        "email":      "h.iraqui@bts.ma",
        "password":   "prof123",
        "department": "DAI",
        "specialty":  "Web Development (HTML/CSS/JavaScript)",
        "classes":    ["DAI2"],
    },
    {
        "first_name": "Nabil",
        "last_name":  "Guerraoui",
        "email":      "n.guerraoui@bts.ma",
        "password":   "prof123",
        "department": "DAI",
        "specialty":  "Databases & SQL",
        "classes":    ["DAI1", "DAI2"],
    },
    {
        "first_name": "Siham",
        "last_name":  "Jouahri",
        "email":      "s.jouahri@bts.ma",
        "password":   "prof123",
        "department": "DAI",
        "specialty":  "Networks & Systems",
        "classes":    ["DAI2"],
    },
    # PME professors
    {
        "first_name": "Ahmed",
        "last_name":  "Nachit",
        "email":      "a.nachit@bts.ma",
        "password":   "prof123",
        "department": "PME",
        "specialty":  "Management & Finance",
        "classes":    ["PME1", "PME2"],
    },
    {
        "first_name": "Loubna",
        "last_name":  "Hakimi",
        "email":      "l.hakimi@bts.ma",
        "password":   "prof123",
        "department": "PME",
        "specialty":  "Marketing & Communication",
        "classes":    ["PME1"],
    },
    {
        "first_name": "Omar",
        "last_name":  "Essafi",
        "email":      "o.essafi@bts.ma",
        "password":   "prof123",
        "department": "PME",
        "specialty":  "Accounting & Taxation",
        "classes":    ["PME2"],
    },
    {
        "first_name": "Sara",
        "last_name":  "Lamrani",
        "email":      "s.lamrani@bts.ma",
        "password":   "prof123",
        "department": "PME",
        "specialty":  "Business English",
        "classes":    ["PME1", "PME2"],
    },
    {
        "first_name": "Mehdi",
        "last_name":  "Fennich",
        "email":      "m.fennich@bts.ma",
        "password":   "prof123",
        "department": "PME",
        "specialty":  "Project Management",
        "classes":    ["PME2"],
    },
]

SUBJECTS = [
    # DAI subjects
    ("Python & Intelligence Artificielle",     "k.bensalem@bts.ma",   "DAI1"),
    ("Python Avancé & Machine Learning",       "k.bensalem@bts.ma",   "DAI2"),
    ("Java & Programmation Orientée Objet",    "fz.elamrani@bts.ma",  "DAI1"),
    ("Développement Web Front-End",            "h.iraqui@bts.ma",     "DAI2"),
    ("Bases de Données & SQL",                 "n.guerraoui@bts.ma",  "DAI1"),
    ("Administration Bases de Données",        "n.guerraoui@bts.ma",  "DAI2"),
    ("Réseaux & Systèmes",                     "s.jouahri@bts.ma",    "DAI2"),
    # PME subjects
    ("Management & Stratégie d'Entreprise",    "a.nachit@bts.ma",     "PME1"),
    ("Finance d'Entreprise",                   "a.nachit@bts.ma",     "PME2"),
    ("Marketing Digital",                      "l.hakimi@bts.ma",     "PME1"),
    ("Comptabilité Générale",                  "o.essafi@bts.ma",     "PME2"),
    ("Business English",                       "s.lamrani@bts.ma",    "PME1"),
    ("Business English Avancé",                "s.lamrani@bts.ma",    "PME2"),
    ("Gestion de Projet",                      "m.fennich@bts.ma",    "PME2"),
]


def seed_professors():
    inserted = 0
    for p in PROFESSORS:
        try:
            cursor.execute(
                """
                INSERT INTO professors (first_name, last_name, email, password_hash,
                                        department, specialty)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (email) DO NOTHING
                RETURNING id
                """,
                (
                    p["first_name"], p["last_name"], p["email"],
                    hash_password(p["password"]),
                    p["department"], p["specialty"],
                ),
            )
            row = cursor.fetchone()
            if not row:
                # Already exists — fetch id
                cursor.execute("SELECT id FROM professors WHERE email=%s", (p["email"],))
                row = cursor.fetchone()

            prof_id = row[0]

            for cls_name in p["classes"]:
                cursor.execute(
                    """
                    INSERT INTO professor_classes (professor_id, class_id)
                    SELECT %s, id FROM classes WHERE name=%s
                    ON CONFLICT DO NOTHING
                    """,
                    (prof_id, cls_name),
                )
            inserted += 1
        except Exception as e:
            print(f"  ERROR inserting professor {p['email']}: {e}")

    print(f"  {inserted}/{len(PROFESSORS)} professors seeded.")


def seed_subjects():
    inserted = 0
    for name, prof_email, cls_name in SUBJECTS:
        try:
            cursor.execute("SELECT id FROM professors WHERE email=%s", (prof_email,))
            prof_row = cursor.fetchone()
            cursor.execute("SELECT id FROM classes WHERE name=%s", (cls_name,))
            cls_row = cursor.fetchone()

            if not prof_row or not cls_row:
                print(f"  SKIP subject '{name}': professor or class not found")
                continue

            cursor.execute(
                """
                INSERT INTO subjects (name, professor_id, class_id)
                VALUES (%s,%s,%s)
                ON CONFLICT DO NOTHING
                """,
                (name, prof_row[0], cls_row[0]),
            )
            inserted += 1
        except Exception as e:
            print(f"  ERROR inserting subject '{name}': {e}")

    print(f"  {inserted}/{len(SUBJECTS)} subjects seeded.")


if __name__ == "__main__":
    print("Seeding professors...")
    seed_professors()
    print("Seeding subjects...")
    seed_subjects()
    print("Done.")
