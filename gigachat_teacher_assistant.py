import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole

# ---------------------------------------------------------------------------
# 0. Загрузка переменных окружения из файла .env
# ---------------------------------------------------------------------------
load_dotenv()

if not os.environ.get("GIGACHAT_CREDENTIALS"):
    print("⚠️ Не найден GIGACHAT_CREDENTIALS. Проверьте файл .env в папке проекта.")
    sys.exit(1)

# ---------------------------------------------------------------------------
# 0.1. Загрузка системного промпта из отдельного файла
# ---------------------------------------------------------------------------
# Файл system_prompt.txt лежит рядом со скриптом.
# Path(__file__).parent — папка, где находится этот .py файл, поэтому
# путь корректно работает независимо от того, откуда вы запустили скрипт.
PROMPT_FILE = Path(__file__).parent / "system_prompt.txt"

if not PROMPT_FILE.exists():
    print(f"⚠️ Не найден файл промпта: {PROMPT_FILE}")
    print("   Создайте system_prompt.txt рядом с teacher_assistant.py.")
    sys.exit(1)

# encoding="utf-8" обязателен: на Windows по умолчанию может открыться в cp1251,
# и русский текст превратится в «кракозябры».
SYSTEM_PROMPT = PROMPT_FILE.read_text(encoding="utf-8").strip()

# ---------------------------------------------------------------------------
# 1. Инициализация клиента GigaChat
# ---------------------------------------------------------------------------
client = GigaChat(
    credentials=os.environ.get("GIGACHAT_CREDENTIALS"),
    scope="GIGACHAT_API_PERS",
    model="GigaChat-2-Max",
    verify_ssl_certs=False,
    streaming=True,
)


# ---------------------------------------------------------------------------
# 2. Функция для получения ответа (с потоковой стилизацией)
# ---------------------------------------------------------------------------
def ask_teacher(question: str) -> str:
    chat = Chat(
        model="GigaChat-2-Max",
        messages=[
            Messages(role=MessagesRole.SYSTEM, content=SYSTEM_PROMPT),
            Messages(role=MessagesRole.USER, content=question),
        ],
    )

    stream = client.stream(chat)

    print("\n🧑‍🏫 Преподаватель:\n", end="", flush=True)

    full_answer = []
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            piece = chunk.choices[0].delta.content
            print(piece, end="", flush=True)
            full_answer.append(piece)

    print()
    return "".join(full_answer)


# ---------------------------------------------------------------------------
# 3. Интерактивный режим (диалог с преподавателем)
# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("🎓 LLM-ассистент в роли преподавателя (GigaChat)")
    print("Введите вопрос или тему для объяснения.")
    print("Команды: /exit — выход, /new — начать новый диалог (очистить контекст)")
    print("=" * 60)

    history = []

    while True:
        try:
            user_input = input("\n👤 Вы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 До свидания!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("/exit", "/quit", "exit", "quit"):
            print("👋 До свидания!")
            break

        if user_input.lower() == "/new":
            history.clear()
            print("🔄 Контекст диалога очищен. Начинаем с чистого листа.")
            continue

        history.append({"role": "user", "content": user_input})

        messages_for_chat = [
            Messages(role=MessagesRole.SYSTEM, content=SYSTEM_PROMPT)
        ]
        for msg in history:
            if msg["role"] == "user":
                messages_for_chat.append(
                    Messages(role=MessagesRole.USER, content=msg["content"])
                )
            elif msg["role"] == "assistant":
                messages_for_chat.append(
                    Messages(role=MessagesRole.ASSISTANT, content=msg["content"])
                )

        chat = Chat(model="GigaChat-2-Max", messages=messages_for_chat)

        try:
            stream = client.stream(chat)

            print("\n🧑‍🏫 Преподаватель:\n", end="", flush=True)

            assistant_reply = []
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    piece = chunk.choices[0].delta.content
                    print(piece, end="", flush=True)
                    assistant_reply.append(piece)

            print()

            history.append(
                {"role": "assistant", "content": "".join(assistant_reply)}
            )

        except Exception as e:
            print(f"\n⚠️ Ошибка при обращении к API: {e}")
            if history and history[-1]["role"] == "user":
                history.pop()


if __name__ == "__main__":
    main()