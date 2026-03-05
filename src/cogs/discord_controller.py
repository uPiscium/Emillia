from discord import Client, Intents, Message
from discord.channel import TextChannel
from langchain_community.llms import Ollama
import tomllib


class DiscordController:
    def __init__(self, global_config: dict, token: str, llm: Ollama) -> None:
        self.__discord_config = global_config.get("discord", {})
        self.__config = self.__load_config()

        self.__token = token
        self.__client = self.__create_client()
        self.__llm = llm

        self.__logging_channel: TextChannel | None = None

    def __create_client(self) -> Client:
        intents = Intents.default()
        client = Client(intents=intents)
        return client

    def __load_config(self) -> dict:
        config_path = self.__discord_config.get("config_path", "")

        if not config_path:
            raise ValueError("Discordの設定ファイルのパスが指定されていません。")

        with open(config_path, "rb") as f:
            config = tomllib.load(f)
        return config

    async def on_ready(self) -> None:
        guild = self.__config.get("Log", {}).get("guild", "")
        channel = self.__config.get("Log", {}).get("channel", "")

        for g in self.__client.guilds:
            if g.name == guild:
                for c in g.channels:
                    if c.name == channel and isinstance(c, TextChannel):
                        self.__logging_channel = c
                        break
                break

        if self.__logging_channel is None:
            print("ログチャンネルが見つかりませんでした。")
            return

        await self.__logging_channel.send("Emilliaが起動しました")

    async def on_message(self, message: Message) -> None:
        if message.author == self.__client.user:
            return

        if self.__client.user is None:
            return

        if self.__client.user in message.mentions:
            user_input = message.content.replace(
                f"<@{self.__client.user.id}>", ""
            ).strip()

            async with message.channel.typing():
                try:
                    response = self.__llm.invoke(user_input)
                    await message.reply(response)
                except Exception as e:
                    await message.reply(f"致命的なエラーが発生しました: {e}")

    def __register_event(self) -> None:
        self.__client.event(self.on_ready)
        self.__client.event(self.on_message)

    def send_log(self, message: str) -> None:
        if self.__logging_channel is not None:
            self.__client.loop.create_task(self.__logging_channel.send(message))

    def run(self) -> None:
        self.__register_event()
        self.__client.run(self.__token)
