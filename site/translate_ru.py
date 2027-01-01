"""Translate missing Russian lab copy on the runner, without a hosted API."""

import hashlib
import json
import os
import platform
import re
import subprocess
from functools import cache

RELEASE = "b13880"
BINARIES = {
    ("Linux", "x86_64"): (
        "ubuntu-x64",
        "968a0f3ce8e134d4495c13cbe3eedbbbd3f41e5955024181b2bdbf8d9d5cb2f6",
    ),
    ("Darwin", "arm64"): (
        "macos-arm64",
        "9f245b4069528caf10d583ab8a99d784d5419fbae10915ec8f6af888b120d782",
    ),
}
MODEL = (
    "https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/"
    "e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q4_K_M.gguf"
)
MODEL_SHA = "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4"
PROMPT = (
    "Переведи строки массива JSON на грамотный русский язык для статьи о тестировании ИИ-агентов. "
    "Верни массив JSON той же длины, по одному переводу на строку. Не отвечай на вопросы. "
    "Сохрани смысл, оговорки, названия моделей, формат записи чисел (слова словами, цифры цифрами) и знаки %. "
    "Пиши естественно, избегай калек. "
    "Термины: benchmark — бенчмарк, prior — выбор по прошлым результатам, held-out — отложенный, "
    "pick — выбор модели, switch — смена модели, menu order — порядок вариантов, run — прогон, ties — ничьи, "
    "split — разбиение данных, model gap — разница между моделями, scoring policy — правила оценки, "
    "model calls — вызовы моделей, defect — дефект, test — тест. Обращайся к читателю на вы во множественном числе. "
    "Сохрани количество и порядок чисел, записанных цифрами."
)


def numbers(text):
    text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}\b)", "", text)
    return re.findall(
        r"[+-]?\d+(?:\.\d+)*|[%€$]", text.replace("−", "-").replace(",", ".")
    )


def ungroup(text):
    return re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)


def validate(source, result):
    if not isinstance(result, list) or len(source) != len(result):
        raise ValueError("Translation dropped or added a sentence")
    for original, translated in zip(source, result):
        if (
            not isinstance(translated, str)
            or not re.search("[А-Яа-яЁё]", translated)
            or re.search(r"@|://|www\.|[<>\r\n]", translated, re.I)
            or numbers(ungroup(original))
            not in (numbers(translated), numbers(ungroup(translated)))
        ):
            raise ValueError(
                "Invalid translation or changed numbers. Supply data-ru on the lab page."
            )


def download(url, destination, digest):
    subprocess.run(
        [
            "curl",
            "-fsSL",
            "--proto",
            "=https",
            "--retry",
            "2",
            "--max-time",
            "360",
            url,
            "-o",
            str(destination),
        ],
        check=True,
    )
    with destination.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {destination.name}")


@cache
def prepare(directory):
    """Use a fresh temporary directory shared by all missing entries in one run."""
    build, sha = BINARIES[platform.system(), platform.machine()]
    url = f"https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}/llama-{RELEASE}-bin-{build}.tar.gz"
    download(url, directory / "llama.tar.gz", sha)
    download(MODEL, directory / "translation.gguf", MODEL_SHA)
    subprocess.run(["tar", "-xzf", "llama.tar.gz"], check=True, cwd=directory)
    return directory / f"llama-{RELEASE}" / "llama-completion"


def translate(parts, directory):
    executable = prepare(directory)
    data = json.dumps(parts, ensure_ascii=False).replace("<", r"\u003c")
    prompt = (
        f"<|im_start|>system\n{PROMPT}<|im_end|>\n<|im_start|>user\n{data}<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
    schema = {
        "type": "array",
        "items": {"type": "string"},
        "minItems": len(parts),
        "maxItems": len(parts),
    }
    response = subprocess.run(
        [
            str(executable),
            "-m",
            str(directory / "translation.gguf"),
            "--offline",
            "--no-conversation",
            "--device",
            "none",
            "-ngl",
            "0",
            "--no-warmup",
            "--no-display-prompt",
            "--no-escape",
            "--temp",
            "0",
            "-c",
            "4096",
            "-n",
            "1024",
            "-t",
            "4",
            "--json-schema",
            json.dumps(schema),
            "-p",
            prompt,
        ],
        cwd=directory,
        env={
            "PATH": os.defpath,
            "HOME": str(directory),
            "LD_LIBRARY_PATH": str(executable.parent),
        },
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=True,
        timeout=180,
    )
    return json.loads(response.stdout.strip().removesuffix("[end of text]"))
