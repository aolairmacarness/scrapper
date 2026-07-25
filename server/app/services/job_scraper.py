from playwright.sync_api import sync_playwright

class JobScraper:

    @staticmethod
    def search(role:str):
        jobs=[]

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(f"https://remoteok.com/remote-{role.replace(' ','-')}-jobs",wait_until="domcontentloaded")

            page.wait_for_selector("tr.job")
            cards = page.locator("tr.job")

            count = min(cards.count(),20)

            for i in range(count):
                card = cards.nth(i)

                try:
                    title =(card.locator("h2").first.text_content() or "").strip()
                    company = (card.locator("h3").first.text_content() or "").strip()
                    locations = [
                        text.strip()
                        for text in card.locator(".location").all_text_contents()
                        if text.strip()
                    ]
                    location = locations[0] if locations else "Remote"
                    href = card.get_attribute("data-href") or ""

                    jobs.append({
                        "title":title,
                        "company":company,
                        "location":location,
                        "url":f"https://remoteok.com{href}",
                        "salary":"",
                        "description":"",
                        "source":"RemoteOK",
                    })

                except Exception as e:
                    print(f"Skipping job: {e}")

            browser.close()
        return jobs

