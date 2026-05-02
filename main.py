import json
from detector import NewsletterSubscriber

def load_config():
    with open("config.json", "r") as f:
        return json.load(f)

if __name__ == "__main__":
    config = load_config()
    
    subscriber = NewsletterSubscriber(
        headless=config.get("headless", True),
        timeout=config.get("timeout", 30),
        test_email=config.get("test_email"),
        first_name=config.get("first_name"),
        last_name=config.get("last_name"),  
        phone=config.get("phone")
    )

    try:
        subscriber.process_csv(
            input_file=config.get("input_csv"),
            output_file=config.get("output_csv"),
            url_column=config.get("url_column", "Store Url"),
            limit=config.get("limit", None)
        )
    finally:
        subscriber.close_driver()
