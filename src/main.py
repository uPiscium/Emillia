from langchain_community.llms import Ollama
import tomllib

from cogs.discord_controller import DiscordController
from cogs.env import Env


env = Env()
with open("settings/global.toml", "rb") as f:
    global_config = tomllib.load(f)

llm = Ollama(base_url=env.ollama_url, model=env.model_name)

if __name__ == "__main__":
    controller = DiscordController(
        global_config=global_config, token=env.token, llm=llm
    )
    controller.run()
