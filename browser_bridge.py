import os
from playwright.sync_api import sync_playwright

class BrowserBridge:
    def __init__(self, target_url="https://arena.ai"):
        self.target_url = target_url
        self.playwright = None
        self.browser = None
        self.page = None

    def start(self):
        self.playwright = sync_playwright().start()
        # Use a persistent context so your login cookies/session are saved automatically
        user_data_dir = os.path.abspath("./browser_profile")
        os.makedirs(user_data_dir, exist_ok=True)
        
        self.browser = self.playwright.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False # Set to True once you're logged in
        )
        self.page = self.browser.new_page()
        self.page.goto(self.target_url)

    def send_message(self, prompt: str) -> str:
        # NOTE: Update these selectors to match https://arena.ai's actual DOM structure
        input_selector = "textarea, input[type='text']"
        send_selector = "button[type='submit'], button:has-text('Send')"
        
        # Type the prompt into the chat box
        self.page.wait_for_selector(input_selector, timeout=60000)
        self.page.fill(input_selector, prompt)
        self.page.click(send_selector)
        
        # Wait for generation to complete (adjust based on UI behavior)
        # Here we wait for the last message element to stabilize
        self.page.wait_for_timeout(3000) # Buffer for stream start
        
        # Simple heuristic: grab the text of the last message bubble
        # (Customize this selector based on the target website's message containers)
        messages = self.page.locator(".message-bubble, article, .chat-message").all_inner_texts()
        return messages[-1] if messages else "Error: No response captured."

    def close(self):
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
