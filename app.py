from flask import Flask, request, jsonify, send_from_directory
from ddgs import DDGS
import json
import os

app = Flask(__name__)

MEMORY_FILE = "knowledge.json"


# ==========================================
# ПАМЯТЬ
# ==========================================

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            return data

    except Exception as error:
        print("Ошибка загрузки памяти:", error)

    return {}


memory = load_memory()


def save_memory():
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as file:
            json.dump(
                memory,
                file,
                ensure_ascii=False,
                indent=4
            )

        return True

    except Exception as error:
        print("Ошибка сохранения:", error)
        return False


# ==========================================
# ОБРАБОТКА ТЕКСТА
# ==========================================

def normalize(text):
    return " ".join(
        text.lower().strip().split()
    )


# ==========================================
# ПОИСК В ИНТЕРНЕТЕ
# ==========================================

def search_internet(question):

    try:

        results = DDGS().text(
            question,
            region="ru-ru",
            safesearch="moderate",
            max_results=5
        )

        results = list(results)

        if not results:
            return None


        answers = []

        for result in results:

            title = result.get(
                "title",
                ""
            )

            body = result.get(
                "body",
                ""
            )

            url = result.get(
                "href",
                ""
            )


            if body:

                text = body.strip()

                if title:
                    text = title + "\n" + text

                if url:
                    text += "\n" + url

                answers.append(text)


        if not answers:
            return None


        return "\n\n".join(
            answers[:5]
        )


    except Exception as error:

        print(
            "Ошибка поиска в интернете:",
            error
        )

        return None


# ==========================================
# ГЛАВНАЯ
# ==========================================

@app.route("/")
def home():

    return send_from_directory(
        ".",
        "index.html"
    )


# ==========================================
# ВОПРОС
# ==========================================

@app.route(
    "/ask",
    methods=["POST"]
)
def ask():

    data = request.get_json(
        silent=True
    ) or {}


    question = str(
        data.get(
            "question",
            ""
        )
    ).strip()


    mode = data.get(
        "mode",
        "memory"
    )


    if not question:

        return jsonify({

            "known": False,

            "message":
                "Напиши вопрос."

        })


    key = normalize(
        question
    )


    # ======================================
    # ПАМЯТЬ
    # ======================================

    if mode == "memory":

        print(
            "Режим: память"
        )


        if key in memory:

            return jsonify({

                "known": True,

                "answer":
                    memory[key],

                "source":
                    "memory"

            })


        return jsonify({

            "known": False,

            "message":
                "Я не знаю ответа на это."

        })


    # ======================================
    # ИНТЕРНЕТ
    # ======================================

    if mode == "internet":

        print(
            "Режим: интернет"
        )

        print(
            "Запрос:",
            question
        )


        answer = search_internet(
            question
        )


        if answer:

            # ВАЖНО:
            # здесь НЕТ memory[key] = answer
            #
            # Интернет-ответ НЕ сохраняется.

            return jsonify({

                "known": True,

                "answer":
                    answer,

                "source":
                    "internet"

            })


        return jsonify({

            "known": False,

            "message":
                "Не удалось найти ответ в интернете."

        })


    # ======================================
    # НЕИЗВЕСТНЫЙ РЕЖИМ
    # ======================================

    return jsonify({

        "known": False,

        "message":
            "Неизвестный режим."

    })


# ==========================================
# ЗАПОМНИТЬ
# ==========================================

@app.route(
    "/teach",
    methods=["POST"]
)
def teach():

    data = request.get_json(
        silent=True
    ) or {}


    question = str(
        data.get(
            "question",
            ""
        )
    ).strip()


    answer = str(
        data.get(
            "answer",
            ""
        )
    ).strip()


    if not question:

        return jsonify({

            "success": False,

            "message":
                "Вопрос пустой."

        })


    if not answer:

        return jsonify({

            "success": False,

            "message":
                "Ответ пустой."

        })


    key = normalize(
        question
    )


    # Только здесь записываем память
    memory[key] = answer


    if save_memory():

        print(
            "Сохранено в память:"
        )

        print(
            question,
            "->",
            answer
        )


        return jsonify({

            "success": True,

            "message":
                "Запомнила!"

        })


    return jsonify({

        "success": False,

        "message":
            "Не удалось сохранить ответ."

    })


# ==========================================
# ОЧИСТКА ПАМЯТИ
# ==========================================

@app.route(
    "/clear_memory",
    methods=["POST"]
)
def clear_memory():

    global memory

    memory = {}

    save_memory()


    return jsonify({

        "success": True,

        "message":
            "Память очищена."

    })


# ==========================================
# ЗАПУСК
# ==========================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )