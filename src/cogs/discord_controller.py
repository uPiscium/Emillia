from __future__ import annotations

from discord import Client, Intents, Message
from discord.channel import TextChannel
from langchain_community.llms import Ollama
import tomllib

from skills.command_tool_store import CommandToolStore
from skills.registry import SkillRegistry
from skills.searxng import (
    SearxngClient,
    SearxngCommandTool,
    SearxngLangChainTool,
)


class DiscordController:
    def __init__(self, global_config: dict, token: str, llm: Ollama) -> None:
        self.__discord_config = global_config.get("discord", {})
        self.__config = self.__load_config()

        self.__token = token
        intents = Intents.default()
        intents.message_content = True
        self.__client = Client(intents=intents)
        self.__llm = llm

        self.__tool_store = CommandToolStore(
            global_config.get("tools", {}).get("store_path")
        )
        self.__skill_registry = SkillRegistry(
            global_config.get("skills", {}).get("store_path")
        )

        search_config = global_config.get("tools", {}).get("searxng", {})
        searx_client = SearxngClient(
            base_url=search_config.get("base_url", ""),
            timeout=search_config.get("timeout", 10.0),
            language=search_config.get("language", "ja"),
        )
        self.__tool_store.register(SearxngCommandTool(searx_client))
        self.__skill_registry.register(SearxngLangChainTool(searx_client))

        self.__agent = self.__skill_registry.build_agent(llm)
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

            if user_input.startswith("/tool"):
                await self.__handle_tool_command(message, user_input)
                return

            async with message.channel.typing():
                try:
                    response = await self.__run_agent(user_input)
                    await message.reply(response)
                except Exception as e:
                    await message.reply(f"致命的なエラーが発生しました: {e}")

    async def __handle_tool_command(self, message: Message, user_input: str) -> None:
        parts = user_input.split()
        if len(parts) < 2:
            await message.reply("ツール名を指定してください。例: /tool echo hello")
            return

        tool_name = parts[1]
        tool_args = parts[2:]

        tool = self.__tool_store.get(tool_name)
        if tool is None:
            await message.reply(f"ツール '{tool_name}' は存在しません。")
            return

        async with message.channel.typing():
            try:
                result = self.__tool_store.execute(tool_name, *tool_args)
            except Exception as exc:
                await message.reply(f"ツール実行中にエラーが発生しました: {exc}")
                return

            if result.ok:
                await message.reply(result.stdout or "(出力なし)")
            else:
                await message.reply(
                    f"ツール実行に失敗しました (コード {result.returncode}):\n{result.stderr}"
                )

    def __register_event(self) -> None:
        self.__client.event(self.on_ready)
        self.__client.event(self.on_message)

    def send_log(self, message: str) -> None:
        if self.__logging_channel is not None:
            self.__client.loop.create_task(self.__logging_channel.send(message))

    async def __run_agent(self, prompt: str) -> str:
        if self.__agent is None:
            return self.__llm.invoke(prompt)

        result = await self.__agent.ainvoke({"input": prompt})
        if isinstance(result, dict):
            return result.get("output") or str(result)
        return str(result)

    def run(self) -> None:
        self.__register_event()
        self.__client.run(self.__token)
