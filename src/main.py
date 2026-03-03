import discord
import os
from langchain_community.llms import Ollama
from dotenv import load_dotenv


load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

OLLAMA_URL = os.getenv("OLLAMA_URL", "")
MODEL_NAME = os.getenv("MODEL_NAME", "")
TOKEN = os.getenv("BOT_TOKEN", "")

llm = Ollama(base_url=OLLAMA_URL, model=MODEL_NAME)


@client.event
async def on_ready():
    print(f"Logged in as {client.user}")


@client.event
async def on_message(message):
    if message.author == client.user:
        return

    # Botへのメンションに反応する
    if client.user in message.mentions:
        if not OLLAMA_URL or not MODEL_NAME:
            await message.reply(
                "OllamaのURLとモデル名が設定されていません。環境変数を確認してください。"
            )
            return

        user_input = message.content.replace(f"<@{client.user.id}>", "").strip()

        # Discordの制限対策: 長い推論時間を考慮し「考え中」を表示
        async with message.channel.typing():
            try:
                # VM1のOllamaへ推論リクエスト
                response = llm.invoke(user_input)
                await message.reply(response)
            except Exception as e:
                await message.reply(f"致命的なエラーが発生しました: {e}")


if __name__ == "__main__":
    client.run(TOKEN)
