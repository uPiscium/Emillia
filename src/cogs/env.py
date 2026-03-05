from dotenv import load_dotenv
import os


class Env:
    def __init__(self):
        load_dotenv()
        self.ollama_url = os.getenv("OLLAMA_URL", "")
        self.model_name = os.getenv("MODEL_NAME", "")
        self.token = os.getenv("BOT_TOKEN", "")
