"""
LinkedIn Bot Scraper
--------------------
Automatiza login no LinkedIn e extração de dados de colaboradores/contatos de
organizações. Parte do pipeline de prospecção do CRM Operations Agent.

Uso:
    from src.scrapers.linkedin_bot import LinkedInBot

    bot = LinkedInBot(headless=True)
    if bot.login(email="...", password="..."):
        results = bot.search_company_employees("Instituto Exemplo", max_results=10)
        print(results)
    bot.close()

Dependências:
    pip install selenium webdriver-manager
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import urllib.parse


class LinkedInBot:
    def __init__(self, headless: bool = False):
        import os
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-notifications")
        
        # Salva a sessão para não precisar logar toda vez
        # Colocamos na pasta do usuário (C:\Users\...) para não dar conflito com o Google Drive!
        profile_path = os.path.join(os.path.expanduser('~'), '.linkedin_bot_profile')
        chrome_options.add_argument(f"--user-data-dir={profile_path}")

        # Anti-detection basics
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        self.driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=chrome_options
        )
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.wait = WebDriverWait(self.driver, 10)

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------

    def login(self, email: str, password: str) -> bool:
        """Faz login no LinkedIn. Retorna True se bem-sucedido."""
        self.driver.get("https://www.linkedin.com/feed/")
        time.sleep(3)
        
        # Se a URL continuou como /feed ou algo similar, já estamos logados (sessão salva)
        if "feed" in self.driver.current_url or "mynetwork" in self.driver.current_url:
            print("[LinkedInBot] Já autenticado via sessão salva!")
            return True

        self.driver.get("https://www.linkedin.com/login")
        try:
            # Tenta preencher automaticamente
            try:
                email_field = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.ID, "username"))
                )
                email_field.send_keys(email)

                password_field = self.driver.find_element(By.ID, "password")
                password_field.send_keys(password)

                submit_button = self.driver.find_element(By.XPATH, '//*[@type="submit"]')
                submit_button.click()
            except Exception:
                print("[LinkedInBot] Formulário não encontrado de primeira. Pode haver CAPTCHA.")

            # Espera até 300 segundos para o carregamento do feed na URL
            print("[LinkedInBot] Aguardando até 300s pelo carregamento do feed...")
            WebDriverWait(self.driver, 300).until(EC.url_contains("feed"))
            return True
        except Exception as e:
            print(f"[LinkedInBot] Login falhou ou tempo esgotado: {e}")
            return False

    def close(self):
        """Encerra o driver."""
        self.driver.quit()

    # ------------------------------------------------------------------
    # Busca de colaboradores
    # ------------------------------------------------------------------

    def search_company_employees(
        self, company_name: str, max_results: int = 5
    ) -> list[dict]:
        """
        Busca colaboradores de uma empresa no LinkedIn.

        Args:
            company_name: Nome da empresa/organização.
            max_results: Número máximo de perfis a retornar.

        Returns:
            Lista de dicts com Name, Title, Profile URL, Company.
        """
        results = []
        try:
            query = urllib.parse.quote(company_name)
            search_url = (
                f"https://www.linkedin.com/search/results/people/?keywords={query}"
            )
            self.driver.get(search_url)

            try:
                # Espera genérica por qualquer resultado de busca usando ARIA roles
                self.wait.until(
                    EC.presence_of_element_located((By.XPATH, "//*[@role='listitem']"))
                )
            except Exception as wait_e:
                print(f"[LinkedInBot] Timeout esperando os resultados. Salvando debug.png e html...")
                self.driver.save_screenshot("debug.png")
                with open("debug.html", "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                raise wait_e

            time.sleep(2)

            # Busca os itens da lista
            person_elements = self.driver.find_elements(By.XPATH, "//*[@role='listitem']")
                
            for person in person_elements:
                try:
                    # Encontra o link do perfil (que contém /in/)
                    profile_link_elem = person.find_element(By.XPATH, ".//a[contains(@href, '/in/')]")
                    profile_url = profile_link_elem.get_attribute("href").split('?')[0]
                    
                    # Extrai o nome do link
                    name = profile_link_elem.text.split('\n')[0].strip()
                    if not name:
                        continue
                        
                    # Extrai o título a partir do texto completo do elemento
                    lines = [l.strip() for l in person.text.split('\n') if l.strip()]
                    title = "Perfil LinkedIn"
                    for i, l in enumerate(lines):
                        if name in l:
                            if i + 1 < len(lines):
                                if "•" in lines[i+1] and i + 2 < len(lines):
                                    title = lines[i+2]
                                else:
                                    title = lines[i+1]
                            break

                    results.append(
                        {
                            "company": company_name,
                            "name": name,
                            "title": title,
                            "linkedin_url": profile_url,
                            "email": None,
                            "source": "linkedin_bot",
                        }
                    )
                    
                    if len(results) >= max_results:
                        break
                except Exception as inner_e:
                    print(f"[LinkedInBot] Erro ao parsear perfil: {inner_e}")
                    continue

        except Exception as e:
            print(f"[LinkedInBot] Erro ao buscar {company_name}: {e}")

        return results

    # ------------------------------------------------------------------
    # Extração de contato
    # ------------------------------------------------------------------

    def extract_contact_info(self, profile_url: str) -> str:
        """
        Tenta acessar o overlay de contato do perfil.
        Geralmente disponível apenas para conexões de 1º grau.

        Returns:
            String com os dados de contato ou mensagem de indisponibilidade.
        """
        try:
            contact_url = profile_url.rstrip("/") + "/overlay/contact-info/"
            self.driver.get(contact_url)

            self.wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "section.pv-contact-info__contact-type")
                )
            )
            time.sleep(1)

            sections = self.driver.find_elements(
                By.CSS_SELECTOR, "section.pv-contact-info__contact-type"
            )
            contact_parts = [s.text.replace("\n", ": ") for s in sections]
            return " | ".join(contact_parts)

        except Exception as e:
            print(f"[LinkedInBot] Contato indisponível para {profile_url}: {e}")
            return "Indisponível"

    # ------------------------------------------------------------------
    # Envio de mensagem
    # ------------------------------------------------------------------

    def send_message(self, profile_url: str, message_text: str) -> bool:
        """
        Visita um perfil e tenta enviar uma mensagem direta.
        Requer conexão de 1º grau com o perfil.

        Returns:
            True se a mensagem foi enviada, False caso contrário.
        """
        try:
            self.driver.get(profile_url)
            time.sleep(3)

            message_buttons = self.driver.find_elements(
                By.XPATH,
                "//button[span[contains(text(), 'Message')] or span[contains(text(), 'Mensagem')]]",
            )

            if not message_buttons:
                print(
                    f"[LinkedInBot] Botão de mensagem não encontrado para {profile_url}. "
                    "Pode não ser conexão de 1º grau."
                )
                return False

            for btn in message_buttons:
                if btn.is_displayed():
                    self.driver.execute_script("arguments[0].click();", btn)
                    break

            msg_box = self.wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div.msg-form__contenteditable")
                )
            )
            msg_box.clear()
            msg_box.send_keys(message_text)
            time.sleep(1)

            send_btn = self.driver.find_element(
                By.CSS_SELECTOR, "button.msg-form__send-button"
            )
            self.driver.execute_script("arguments[0].click();", send_btn)
            print(f"[LinkedInBot] Mensagem enviada para {profile_url}")

            try:
                close_btn = self.driver.find_element(
                    By.CSS_SELECTOR,
                    "button.msg-overlay-bubble-header__control--close-btn",
                )
                self.driver.execute_script("arguments[0].click();", close_btn)
            except Exception:
                pass

            return True

        except Exception as e:
            print(f"[LinkedInBot] Falha ao enviar mensagem para {profile_url}: {e}")
            return False


# ------------------------------------------------------------------
# Ponto de entrada para teste rápido
# ------------------------------------------------------------------
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv()

    LI_EMAIL = os.getenv("LINKEDIN_EMAIL")
    LI_PASSWORD = os.getenv("LINKEDIN_PASSWORD")

    if not LI_EMAIL or not LI_PASSWORD:
        print("Configure LINKEDIN_EMAIL e LINKEDIN_PASSWORD no .env para testar.")
    else:
        bot = LinkedInBot(headless=False)
        if bot.login(LI_EMAIL, LI_PASSWORD):
            print("Login OK. Buscando colaboradores da 'Instituto Filantropia'...")
            profiles = bot.search_company_employees("Instituto Filantropia", max_results=3)
            for p in profiles:
                print(p)
        bot.close()
