import os
import csv
import time
from dotenv import load_dotenv
from scrapers.linkedin_bot import LinkedInBot

# Load environment variables
load_dotenv()

def main():
    print("=== LeadHunter: Agnostic LinkedIn Scraper ===")
    
    email = os.getenv("LINKEDIN_EMAIL")
    password = os.getenv("LINKEDIN_PASSWORD")
    
    if not email or not password:
        print("Erro: Credenciais do LinkedIn não encontradas no .env")
        return

    # Check for input file
    input_file = "input_companies.csv"
    output_file = "leads_encontrados.csv"
    
    if not os.path.exists(input_file):
        print(f"Criando {input_file} de exemplo...")
        with open(input_file, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["nome_empresa"])
            writer.writerow(["Instituto Ayrton Senna"])
            writer.writerow(["Natura"])
        print(f"Por favor, edite o arquivo {input_file} e rode novamente.")
        return

    # Read input companies
    empresas = []
    with open(input_file, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if "nome_empresa" in row and row["nome_empresa"].strip():
                empresas.append(row["nome_empresa"].strip())

    if not empresas:
        print(f"Nenhuma empresa encontrada em {input_file}.")
        return

    print(f"Iniciando busca para {len(empresas)} empresa(s)...")

    # Start bot
    bot = LinkedInBot(headless=False)
    
    try:
        bot.login(email, password)
        
        # Prepare output file
        file_exists = os.path.exists(output_file)
        with open(output_file, mode='a', newline='', encoding='utf-8') as f_out:
            writer = csv.writer(f_out)
            if not file_exists:
                writer.writerow(["empresa_alvo", "nome", "cargo", "linkedin_url"])

            for empresa in empresas:
                print(f"\n>> Buscando decisores para: {empresa}")
                pessoas = bot.search_company_people(empresa, max_results=5)
                
                if not pessoas:
                    print("   Nenhum contato encontrado.")
                    continue
                
                for p in pessoas:
                    print(f"   Encontrado: {p.get('name')} - {p.get('title')}")
                    writer.writerow([
                        empresa,
                        p.get("name", ""),
                        p.get("title", ""),
                        p.get("linkedin_url", "")
                    ])
                
                # Small delay between companies
                time.sleep(3)
                
    except Exception as e:
        print(f"\n[Erro Crítico]: {e}")
    finally:
        bot.close()
        print(f"\nBusca finalizada! Resultados salvos em {output_file}")

if __name__ == "__main__":
    main()
