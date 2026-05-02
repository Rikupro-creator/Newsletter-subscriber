import csv
import time
import re
import random
from datetime import datetime, timedelta
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException
from bs4 import BeautifulSoup
import requests
from requests.exceptions import RequestException

class NewsletterSubscriber:
    def __init__(self, headless=True, timeout=30, test_email="test@example.com", first_name="Test", last_name="User", phone="5555555555"):
        self.headless = headless
        self.timeout = timeout
        self.test_email = test_email
        self.first_name = first_name
        self.last_name = last_name
        self.phone = phone
        self.driver = None
        self.setup_driver()
        self.newsletter_keywords = self.get_newsletter_keywords()
        self.countries = ["United States", "Canada", "United Kingdom", "Germany", "France", 
                         "Australia", "Japan", "Brazil", "India", "Spain"]
        self.genders = ["Male", "Female", "Other", "Prefer not to say"]

    def get_random_date(self):
        # Generate random date between 18-80 years ago
        end_date = datetime.now() - timedelta(days=365*18)
        start_date = end_date - timedelta(days=365*62)
        random_date = start_date + timedelta(days=random.randint(0, (end_date - start_date).days))
        return random_date.strftime("%Y-%m-%d")

    def get_newsletter_keywords(self):
        return [
            'newsletter', 'subscribe', 'sign up', 'get updates', 'join our list', 'Get the latest news',
            'email alerts', 'mailing list', 'receive offers', 'get deals', 'Subscribe to the Newsletter',
            'exclusive offers', 'never miss out', 'stay connected', 'stay on track', 'E-Mail-Adresse',
            'cutting-edge news', 'exclusive deals', 'special offers', 'new products',
            'store events', 'decor inspiration', 'design advice', 'Der agora42-Newsletter',
            'abonnieren', 'melde dich an', 'e-mail-newsletter', 'angebote erhalten',
            'abonnez-vous', 'inscrivez-vous', 'recevez des offres', 'Suscribete a nuestra Newsletter',
            'suscríbete', 'boletín', 'recibe ofertas', 'Reste au courant.', 'Suscríbete a nuestra Newsletter y recibe contenido exclusivo',
            'email address', 'your email', 'enter your email', 'first name', 'last name', 'ABONNIEREN',
            'Abonniere jetzt unseren Newsletter', 'Your email here', 'Jetzt anmelden', "Subscriu-t'hi",
            'Ihre Email-Adresse', 'Anmelden'
        ]

    def setup_driver(self):
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        )
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(self.timeout)
        except Exception as e:
            print(f"Failed to initialize WebDriver: {e}")

    def close_driver(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

    def normalize_url(self, url, base_url=None):
        if not url:
            return None
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            if base_url:
                return urljoin(base_url, url)
            url = 'https://' + url
        return url.rstrip('/')

    def get_page(self, url):
        for attempt in range(2):
            try:
                response = requests.get(url, timeout=self.timeout)
                if response.status_code == 200:
                    return response.text, True
            except RequestException:
                pass
            
            if self.driver:
                try:
                    self.driver.get(url)
                    time.sleep(5)
                    return self.driver.page_source, False
                except WebDriverException as e:
                    print(f"Selenium failed to load {url} (attempt {attempt+1}): {e}")
                    if attempt == 0:
                        self.close_driver()
                        self.setup_driver()
        return None, False

    def find_newsletter_forms(self, soup):
        forms = []
        for form in soup.find_all('form'):
            inputs = form.find_all(['input', 'textarea', 'select'])
            email_fields = [
                field for field in inputs 
                if field.get('type', '').lower() == 'email' or 
                'email' in field.get('name', '').lower() or
                'email' in field.get('placeholder', '').lower() or
                'email' in field.get('id', '').lower()
            ]
            if email_fields:
                form_data = {
                    'form': form,
                    'email_fields': email_fields,
                    'other_fields': [
                        field for field in inputs 
                        if field not in email_fields and 
                        field.get('type') not in ['hidden', 'submit', 'button']
                    ],
                    'submit_buttons': form.find_all(['input', 'button'], {'type': ['submit', 'button']})
                }
                forms.append(form_data)
        return forms

    def get_xpath(self, element):
        components = []
        child = element if element.name else element.parent
        for parent in child.parents:
            siblings = parent.find_all(child.name, recursive=False)
            components.append(
                child.name +
                (f"[{siblings.index(child)+1}]" if len(siblings) > 1 else '')
            )
            child = parent
        components.reverse()
        return '/%s' % '/'.join(components)

    def handle_special_fields(self, field, input_element):
        field_type = field.get('type', '').lower()
        field_name = field.get('name', '').lower()
        field_id = field.get('id', '').lower()
        
        # Handle select dropdowns
        if field.name == 'select':
            try:
                select = Select(input_element)
                options = [opt.text for opt in select.options if opt.text]
                if options:
                    # Try to find country dropdowns
                    if any(keyword in field_name or keyword in field_id 
                          for keyword in ['country', 'pays', 'país', 'land']):
                        for country in self.countries:
                            for opt in options:
                                if country.lower() in opt.lower():
                                    select.select_by_visible_text(opt)
                                    return True
                    
                    # Try to find gender dropdowns
                    if any(keyword in field_name or keyword in field_id 
                          for keyword in ['gender', 'sex', 'geschlecht', 'genre']):
                        for gender in self.genders:
                            for opt in options:
                                if gender.lower() in opt.lower():
                                    select.select_by_visible_text(opt)
                                    return True
                    
                    # Random selection for other dropdowns
                    select.select_by_index(random.randint(1, len(options)-1))
                    return True
            except:
                return False
        
        # Handle radio buttons
        elif field_type == 'radio':
            try:
                input_element.click()
                return True
            except:
                return False
        
        # Handle checkboxes
        elif field_type == 'checkbox':
            try:
                if random.choice([True, False]):  # 50% chance to check
                    if not input_element.is_selected():
                        input_element.click()
                return True
            except:
                return False
        
        # Handle date fields
        elif field_type == 'date' or 'date' in field_name or 'date' in field_id:
            try:
                input_element.send_keys(self.get_random_date())
                return True
            except:
                return False
        
        return False

    def fill_and_submit_form(self, form_data):
        try:
            form_element = self.driver.find_element(By.XPATH, self.get_xpath(form_data['form']))
            
            # Fill email fields first
            for field in form_data['email_fields']:
                try:
                    input_element = self.driver.find_element(By.XPATH, self.get_xpath(field))
                    input_element.clear()
                    input_element.send_keys(self.test_email)
                except:
                    continue
            
            # Fill other fields
            for field in form_data['other_fields']:
                try:
                    input_element = self.driver.find_element(By.XPATH, self.get_xpath(field))
                    
                    # First try to handle special fields (select, radio, checkbox, date)
                    if self.handle_special_fields(field, input_element):
                        continue
                    
                    # Handle regular text fields
                    field_name = field.get('name', '').lower()
                    field_type = field.get('type', 'text').lower()
                    
                    if 'first' in field_name:
                        input_element.send_keys(self.first_name)
                    elif 'last' in field_name:
                        input_element.send_keys(self.last_name)
                    elif 'name' in field_name:
                        input_element.send_keys(f"{self.first_name} {self.last_name}")
                    elif 'phone' in field_name or 'tel' in field_name or field_type == 'tel':
                        input_element.send_keys(self.phone)
                    elif 'zip' in field_name or 'postal' in field_name:
                        input_element.send_keys(str(random.randint(10000, 99999)))
                    elif 'city' in field_name:
                        input_element.send_keys(random.choice(["New York", "London", "Berlin", "Paris", "Tokyo"]))
                    elif 'address' in field_name:
                        input_element.send_keys(f"{random.randint(1, 999)} Main St")
                    else:
                        # For unknown fields, send some generic text
                        input_element.send_keys("test")
                except:
                    continue
            
            # Submit form
            if form_data['submit_buttons']:
                for button in form_data['submit_buttons']:
                    try:
                        submit_element = self.driver.find_element(By.XPATH, self.get_xpath(button))
                        submit_element.click()
                        time.sleep(3)
                        return True
                    except:
                        continue
            
            form_element.submit()
            time.sleep(3)
            return True
        except Exception as e:
            print(f"Error submitting form: {e}")
            return False

    def process_newsletter_subscription(self, url):
        base_url = self.normalize_url(url)
        if not base_url:
            return {
                'store_url': url,
                'subscription_status': 'failed',
                'detection_method': 'none',
                'details': 'Invalid URL',
                'form_found': False
            }

        result = {
            'store_url': base_url,
            'subscription_status': 'failed',
            'detection_method': 'none',
            'details': 'Could not load page',
            'form_found': False
        }
        
        try:
            if not self.driver:
                self.setup_driver()
                
            self.driver.get(base_url)
            time.sleep(5)
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            forms = self.find_newsletter_forms(soup)
            
            if not forms:
                newsletter_links = []
                for link in soup.find_all('a', href=True):
                    link_text = link.get_text(' ', strip=True).lower()
                    href = link['href'].lower()
                    if any(keyword in link_text or keyword in href for keyword in self.newsletter_keywords):
                        newsletter_links.append(link)
                        
                for link in newsletter_links[:2]:
                    try:
                        link_url = self.normalize_url(link['href'], base_url)
                        self.driver.get(link_url)
                        time.sleep(3)
                        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                        forms = self.find_newsletter_forms(soup)
                        if forms:
                            result['detection_method'] = 'newsletter_link'
                            result['details'] = f"Found via newsletter link: {link.get_text(strip=True)[:50]}"
                            break
                    except:
                        continue
                        
            if forms:
                result['form_found'] = True
                for form in forms:
                    if self.fill_and_submit_form(form):
                        result['subscription_status'] = 'success'
                        result['detection_method'] = 'form_submission'
                        result['details'] = "Successfully submitted newsletter form"
                        break
                    else:
                        result['details'] = "Found form but failed to submit"
            else:
                result['details'] = "No newsletter form found"
                
        except Exception as e:
            result['details'] = str(e)
            
        return result

    def process_csv(self, input_file, output_file, url_column='Store Url', limit=None):
        results = []
        summary = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'forms_found': 0,
            'detection_methods': {}
        }
        
        try:
            with open(input_file, mode='r', encoding='utf-8') as infile:
                reader = csv.DictReader(infile)
                for i, row in enumerate(reader):
                    if limit and i >= limit:
                        break
                        
                    url = row.get(url_column, '').strip()
                    if not url:
                        continue
                        
                    summary['total'] += 1
                    print(f"Processing: {url}")
                    
                    result = self.process_newsletter_subscription(url)
                    record = {
                        'store_url': result['store_url'],
                        'subscription_status': result['subscription_status'],
                        'detection_method': result['detection_method'],
                        'details': result['details'],
                        'form_found': result['form_found']
                    }
                    results.append(record)
                    
                    if result['subscription_status'] == 'success':
                        summary['success'] += 1
                        summary['detection_methods'][result['detection_method']] = (
                            summary['detection_methods'].get(result['detection_method'], 0) + 1)
                    else:
                        summary['failed'] += 1
                        
                    if result['form_found']:
                        summary['forms_found'] += 1
                        
                    time.sleep(3)
            
            # Write results to CSV with proper formatting
            with open(output_file, mode='w', newline='', encoding='utf-8') as outfile:
                writer = csv.DictWriter(outfile, fieldnames=[
                    'store_url', 'subscription_status', 'detection_method',
                    'details', 'form_found'
                ])
                writer.writeheader()
                writer.writerows(results)
                
                # Write summary section
                outfile.write('\nSUMMARY\n')
                outfile.write(f"Total websites processed,{summary['total']}\n")
                outfile.write(f"Successful subscriptions,{summary['success']}\n")
                outfile.write(f"Failed subscriptions,{summary['failed']}\n")
                outfile.write(f"Forms found,{summary['forms_found']}\n")
                outfile.write(f"Success rate,{summary['success']/summary['total']*100:.2f}%\n")
                
                if summary['detection_methods']:
                    outfile.write("\nDetection Methods (successful subscriptions)\n")
                    for method, count in summary['detection_methods'].items():
                        outfile.write(f"{method},{count}\n")
                        
            print(f"\nProcessing complete. Results saved to: {output_file}")
            
        except Exception as e:
            print(f"\nError processing CSV: {e}")