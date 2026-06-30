# LeadHunter

Uma ferramenta de código aberto para prospecção automatizada de Leads no LinkedIn, totalmente agnóstica de CRM. Desenvolvida para rodar com inteligência via Selenium.

## 🚀 Como Funciona
O LeadHunter recebe uma lista de empresas (CSV), acessa o LinkedIn de forma automatizada e extrai os perfis dos decisores (funcionários, cargos e URLs) vinculados a essas empresas, salvando tudo em uma planilha de resultados.

## ⚙️ Instalação

1. Clone o repositório:
```bash
git clone https://github.com/somosbantu-create/leadhunter.git
cd leadhunter
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Configure o ambiente:
Renomeie o arquivo `.env.example` para `.env` e insira as suas credenciais do LinkedIn.

## 🏃 Como Usar

1. Rode o script uma vez para que ele crie o arquivo de exemplo `input_companies.csv`:
```bash
python leadhunter.py
```

2. Edite o arquivo `input_companies.csv` adicionando os nomes das empresas que você deseja prospectar.

3. Rode o script novamente:
```bash
python leadhunter.py
```

Os resultados serão acumulados no arquivo `leads_encontrados.csv`.

## 🛡️ Aviso Legal
Este robô simula o comportamento humano para evitar bloqueios, armazenando cookies localmente na pasta `chrome_profile`. Evite extrair centenas de empresas de uma vez para preservar a saúde da sua conta do LinkedIn.
