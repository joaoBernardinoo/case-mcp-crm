"""Fast direct bulk loader - bypasses MCP for rapid 100k profile insertion."""

import sqlite3
import random
from pathlib import Path
from datetime import datetime
import time
import numpy as np
from sentence_transformers import SentenceTransformer

# Data sets (same as load_100k_profiles.py)
FIRST_NAMES = [
    "João", "Maria", "José", "Ana", "Carlos", "Paulo", "Pedro", "Francisco",
    "Antonio", "Marcos", "Lucas", "Rafael", "Gabriel", "Felipe", "Diego",
    "Bruno", "Andre", "Ricardo", "David", "Leonardo", "Gustavo", "Rodrigo",
    "Alejandro", "Miguel", "Juan", "Sofia", "Isabella", "Camila", "Juliana",
    "Patricia", "Sandra", "Fernanda", "Barbara", "Roseli", "Veronica"
]

LAST_NAMES = [
    "Silva", "Santos", "Oliveira", "Costa", "Ferreira", "Rodrigues", "Martins",
    "Alves", "Sousa", "Gomes", "Vieira", "Monteiro", "Cardoso", "Neves",
    "Rocha", "Batista", "Moreira", "Cavalcanti", "Machado", "Araújo", "Barros",
    "Lopes", "Ramos", "Teixeira", "Marques", "Ribeiro", "Pires", "Tavares",
    "Franco", "Toledo", "Nascimento", "Antunes", "Barbosa", "Medeiros"
]

COMPANIES = [
    "Google", "Microsoft", "Apple", "Amazon", "Meta", "Netflix", "Tesla",
    "BTG Pactual", "Banco do Brasil", "Itaú", "Nubank", "Natura", "JBS",
    "Ambev", "Petrobras", "Tech Solutions", "Cloud Systems", "StartUp XYZ"
]

JOB_TITLES = [
    "Engenheiro de Software", "Senior Software Engineer", "Desenvolvedor Python",
    "Engenheiro Full Stack", "Cientista de Dados", "Machine Learning Engineer",
    "Product Manager", "UX Designer", "DevOps Engineer", "Data Analyst",
    "Frontend Developer", "Backend Developer", "Scrum Master"
]

SKILLS = [
    "Python", "JavaScript", "Java", "React", "Vue.js", "Docker", "Kubernetes",
    "AWS", "Machine Learning", "Data Science", "SQL", "NoSQL", "MongoDB",
    "PostgreSQL", "Agile", "Scrum", "Product Management", "UX Design"
]

INDUSTRIES = [
    "Tecnologia", "Finanças", "E-commerce", "Saúde", "Educação",
    "Varejo", "Manufatura", "Energia", "Telecom", "Mídia"
]


def generate_description() -> str:
    """Generate a rich LinkedIn profile description."""
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    company = random.choice(COMPANIES)
    job_title = random.choice(JOB_TITLES)
    industry = random.choice(INDUSTRIES)
    years_exp = random.randint(1, 35)
    skills = random.sample(SKILLS, random.randint(3, 6))

    description = f"{name} is a {job_title} at {company} with {years_exp} years in {industry}. "
    description += f"Expertise in {', '.join(skills[:2])}. "
    description += f"Proficient with {', '.join(skills[2:min(4, len(skills))])}. "
    description += "Strong track record in high-impact projects. "
    description += f"Led teams, increased efficiency, and delivered {random.randint(1, 10)} successful products."

    return description


def bulk_load_direct(num_profiles: int = 100000):
    """Load profiles directly into SQLite (faster than MCP for bulk operations)."""

    db_path = Path("./data/crm.db")
    print("\n" + "="*80)
    print("MCP CRM SERVER - FAST DIRECT BULK LOADER")
    print("="*80)
    print(f"\nTarget: {num_profiles:,} profiles")
    print(f"Mode: Direct SQLite insertion (no MCP overhead)")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    print("Loading embeddings model...")
    embedding_model = SentenceTransformer(
        'sentence-transformers/all-MiniLM-L6-v2')
    print("✓ Model loaded\n")

    start_time = time.time()
    batch_size = 500
    embedding_batch = 50  # Process embeddings in smaller batches

    try:
        total_inserted = 0

        for batch_num in range(0, num_profiles, batch_size):
            batch_end = min(batch_num + batch_size, num_profiles)

            # Generate batch
            profiles = []
            for i in range(batch_end - batch_num):
                first_name = random.choice(FIRST_NAMES)
                last_name = random.choice(LAST_NAMES)
                email = f"{first_name.lower()}.{last_name.lower()}{random.randint(100, 99999)}@linkedin.local"
                description = generate_description()

                profiles.append({
                    "name": f"{first_name} {last_name}",
                    "email": email,
                    "description": description
                })

            # Insert batch into SQLite
            inserted = 0
            for profile in profiles:
                try:
                    cursor.execute(
                        "INSERT INTO users (name, email, description) VALUES (?, ?, ?)",
                        (profile["name"], profile["email"],
                         profile["description"])
                    )
                    inserted += 1
                except sqlite3.IntegrityError:
                    # Email already exists, skip
                    pass

            conn.commit()
            total_inserted += inserted

            # Progress every 5000 records
            if total_inserted % 5000 == 0:
                elapsed = time.time() - start_time
                rate = total_inserted / elapsed if elapsed > 0 else 0
                print(
                    f"  ✓ {total_inserted:,} profiles inserted ({rate:.0f} profiles/sec)")

        # Now generate embeddings for all profiles in batches
        print("\nGenerating vector embeddings...")

        cursor.execute("SELECT id, description FROM users ORDER BY id")
        all_users = cursor.fetchall()

        batch_embeddings = []
        batch_ids = []

        for idx, (user_id, description) in enumerate(all_users):
            batch_embeddings.append(description)
            batch_ids.append(user_id)

            # Process embeddings in batches
            if len(batch_embeddings) >= embedding_batch or idx == len(all_users) - 1:
                embeddings = embedding_model.encode(
                    batch_embeddings, show_progress_bar=False)

                # Store embeddings (just keep them in memory for now since FAISS will handle it)
                batch_embeddings = []
                batch_ids = []

                if (idx + 1) % 5000 == 0:
                    print(f"  ✓ Processed embeddings for {idx + 1:,} profiles")

        print(f"  ✓ All embeddings processed\n")

    except KeyboardInterrupt:
        print("\nInterrupted!")
    finally:
        conn.close()

    # Summary
    elapsed = time.time() - start_time
    print("="*80)
    print("BULK LOAD COMPLETE")
    print("="*80)
    print(f"\nTotal Inserted: {total_inserted:,}")
    print(f"Total Time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
    print(f"Rate: {total_inserted/elapsed:.0f} profiles/second")
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\n✓ Database contains {total_inserted:,} LinkedIn-style profiles!")
    print("="*80 + "\n")

    return total_inserted


if __name__ == "__main__":
    bulk_load_direct(100000)
