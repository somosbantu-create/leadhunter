from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import urllib.parse
import re

class LinkedInBot:
    def __init__(self, headless=False):
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-notifications")

        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)

    def login(self, email, password):
        """Logs into LinkedIn."""
        self.driver.get('https://www.linkedin.com/login')

        try:
            # Wait for email field
            email_field = self.wait.until(EC.presence_of_element_located((By.ID, "username")))
            email_field.send_keys(email)

            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(password)

            submit_button = self.driver.find_element(By.XPATH, '//*[@type="submit"]')
            submit_button.click()

            # Wait until we see the feed indicating successful login
            self.wait.until(EC.presence_of_element_located((By.ID, "global-nav")))
            return True
        except Exception as e:
            print(f"Login failed: {e}")
            return False

    def close(self):
        self.driver.quit()

    def search_company_employees(self, company_name, max_results=5):
        """Searches for a company and returns a list of employee profiles."""
        results = []
        try:
            # URL encode the company name for the search query
            query = urllib.parse.quote(company_name)
            # Search for people working at the company
            search_url = f"https://www.linkedin.com/search/results/people/?keywords={query}"
            self.driver.get(search_url)

            # Wait for search results to load
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "ul.reusable-search__entity-result-list")))
            time.sleep(2) # Give it a bit more time to settle

            # Find person elements
            person_elements = self.driver.find_elements(By.CSS_SELECTOR, "li.reusable-search__result-container")

            for person in person_elements[:max_results]:
                try:
                    # Extract Name
                    name_elem = person.find_element(By.CSS_SELECTOR, "span[dir='ltr']")
                    name = name_elem.text.split('\n')[0] if name_elem.text else "Unknown"

                    # Extract Title/Headline
                    try:
                        title_elem = person.find_element(By.CSS_SELECTOR, "div.entity-result__primary-subtitle")
                        title = title_elem.text
                    except:
                        title = "No title"

                    # Extract Profile URL
                    try:
                        link_elem = person.find_element(By.CSS_SELECTOR, "a.app-aware-link")
                        profile_url = link_elem.get_attribute("href")
                        # Clean up URL (remove tracking parameters)
                        profile_url = profile_url.split('?')[0]
                    except:
                        profile_url = "No URL"

                    results.append({
                        "Company": company_name,
                        "Name": name,
                        "Title": title,
                        "Profile URL": profile_url,
                        "Contact Info": "Requires visiting profile" # Harder to get from search results directly
                    })
                except Exception as inner_e:
                    print(f"Error parsing a person: {inner_e}")
                    continue

        except Exception as e:
            print(f"Error searching for {company_name}: {e}")

        return results

    def extract_contact_info(self, profile_url):
        """Visits a profile URL and attempts to extract contact info (requires connection usually)."""
        try:
            # Navigate to the contact info overlay
            contact_url = profile_url.rstrip('/') + "/overlay/contact-info/"
            self.driver.get(contact_url)

            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "section.pv-contact-info__contact-type")))
            time.sleep(1)

            contact_text = []
            sections = self.driver.find_elements(By.CSS_SELECTOR, "section.pv-contact-info__contact-type")
            for section in sections:
                contact_text.append(section.text.replace('\n', ': '))

            return " | ".join(contact_text)
        except Exception as e:
            print(f"Could not get contact info for {profile_url}: {e}")
            return "Not available"

    def send_message(self, profile_url, message_text):
        """Visits a profile and attempts to send a message."""
        try:
            self.driver.get(profile_url)
            time.sleep(3) # Wait for profile to load

            # Find the Message button (the exact selector can vary heavily on LinkedIn)
            # This is a generic approach looking for buttons containing "Message" or "Mensagem"
            message_buttons = self.driver.find_elements(By.XPATH, "//button[span[contains(text(), 'Message')] or span[contains(text(), 'Mensagem')]]")

            if not message_buttons:
                 # Sometimes it's inside the "More" dropdown
                 print(f"Direct message button not found for {profile_url}. Might not be a 1st degree connection.")
                 return False

            # Click the first visible message button
            for btn in message_buttons:
                if btn.is_displayed():
                    self.driver.execute_script("arguments[0].click();", btn)
                    break

            # Wait for message overlay to appear
            msg_box = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.msg-form__contenteditable")))

            # Clear any existing text and type the message
            msg_box.clear()
            msg_box.send_keys(message_text)

            time.sleep(1)

            # Find and click the send button
            send_btn = self.driver.find_element(By.CSS_SELECTOR, "button.msg-form__send-button")


            self.driver.execute_script("arguments[0].click();", send_btn)
            print(f"Simulated sending message to {profile_url}: {message_text}")

            # Close the message overlay
            close_btn = self.driver.find_element(By.CSS_SELECTOR, "button.msg-overlay-bubble-header__control--close-btn")
            if close_btn:
                self.driver.execute_script("arguments[0].click();", close_btn)

            return True

        except Exception as e:
            print(f"Failed to send message to {profile_url}: {e}")
            return False

if __name__ == "__main__":
    # A simple test stub
    print("LinkedIn Bot initialized.")
