import json
import os
import subprocess
import sys
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import requests
from bs4 import BeautifulSoup, Tag
from numpy.typing import NDArray


class Record(TypedDict):
    source: str
    text: str
    embedding: list[float]


# Configuration

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "nomic-embed-text"
CODING_MODEL = "ollama_chat/qwen3.5:9b"

DATABASE = Path("knowledge.json")
CONTEXT = Path("rag_context.md")

CHUNK_SIZE = 1200
TOP_K = 5
MAX_ATTEMPTS = 3

MQTT_BROKER = os.getenv("MQTT_BROKER", "192.168.232.253")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPICS = [
    "arduino/thermo",
    "arduino/distance",
    "arduino/knob",
    "arduino/movement",
    "arduino/buttons",
]

SOURCE_FILES = ["app.py", "mqtt_service.py"]
TEST_FILES = ["test_app.py"]

DOCUMENTATION = [
    "https://docs.python.org/3.12/tutorial/controlflow.html",
    "https://docs.python.org/3.12/tutorial/datastructures.html",
    "https://docs.python.org/3.12/tutorial/errors.html",
    "https://docs.python.org/3.12/library/json.html",
    "https://docs.python.org/3.12/library/threading.html",
    "https://docs.python.org/3.12/library/unittest.mock.html",
    "https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html",
    "https://eclipse.dev/paho/files/paho.mqtt.python/html/migrations.html",
    "https://flask.palletsprojects.com/en/stable/quickstart/",
    "https://flask.palletsprojects.com/en/stable/testing/",
    "https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch",
    "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events",
    "https://docs.pytest.org/en/stable/how-to/assert.html",
    "https://docs.pytest.org/en/stable/how-to/fixtures.html",
]

os.chdir(Path(__file__).resolve().parent)
os.environ["OLLAMA_API_BASE"] = OLLAMA_URL


# Generate embeddings using Ollama

def embed(texts: list[str]) -> list[list[float]]:
    response = requests.post(
        OLLAMA_URL + "/api/embed",
        json={
            "model": EMBED_MODEL,
            "input": texts
        },
        timeout=300
    )

    response.raise_for_status()

    payload = cast(dict[str, object], response.json())
    return cast(list[list[float]], payload["embeddings"])


# Download and index documentation

def build_knowledge() -> None:

    records: list[Record] = []

    for url in DOCUMENTATION:

        print("Downloading:", url)

        response = requests.get(url, timeout=60)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for tag in soup.select(
            "script, style, nav, header, footer"
        ):
            tag.decompose()

        main = soup.find("main")
        if not isinstance(main, Tag):
            main = soup.body if soup.body is not None else soup
        text = main.get_text(" ", strip=True)

        chunks = [
            text[i:i + CHUNK_SIZE]
            for i in range(0, len(text), CHUNK_SIZE - 200)
        ]

        for start in range(0, len(chunks), 16):

            batch = chunks[start:start + 16]

            vectors = embed([
                "search_document: " + chunk
                for chunk in batch
            ])

            for chunk, vector in zip(batch, vectors):

                records.append({
                    "source": url,
                    "text": chunk,
                    "embedding": vector
                })

    DATABASE.write_text(
        json.dumps(records),
        encoding="utf-8"
    )

    print("Indexed chunks:", len(records))


# Retrieve relevant documentation

def retrieve(task: str) -> None:

    records = cast(
        list[Record],
        json.loads(DATABASE.read_text(encoding="utf-8"))
    )

    if not records:
        raise RuntimeError("Knowledge base is empty. Run with --index first.")

    query = np.array(
        embed(["search_query: " + task])[0],
        dtype=np.float64
    )

    vectors = np.array(
        [record["embedding"] for record in records],
        dtype=np.float64
    )

    denom = cast(
        NDArray[np.float64],
        np.linalg.norm(vectors, axis=1)
        * float(np.linalg.norm(query))
        + 1e-12
    )
    scores = cast(NDArray[np.float64], (vectors @ query) / denom)

    indexes = cast(
        list[int],
        np.argsort(scores)[-TOP_K:][::-1].tolist()
    )

    sections = [
        "# Retrieved Technical Documentation"
    ]

    for index in indexes:

        record = records[index]

        print("Retrieved:", record["source"])

        sections.append(
            "Source: " + record["source"]
            + "\n\n" + record["text"]
        )

    CONTEXT.write_text(
        "\n\n---\n\n".join(sections),
        encoding="utf-8"
    )


# Execute a shell command

def run(command: list[str]) -> tuple[int, str]:

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        errors="replace",
        check=False
    )

    output = result.stdout + result.stderr

    print(output)

    return result.returncode, output


# Validate generated code

def test_project() -> tuple[int, str]:

    code, output = run([
        sys.executable,
        "-m",
        "py_compile",
        *SOURCE_FILES,
        *TEST_FILES,
    ])

    if code != 0:
        return code, output

    code, output = run([
        sys.executable,
        "-m",
        "pytest",
        "-q",
    ])

    if code != 0:
        return code, output

    return run([
        sys.executable,
        "-c",
        (
            "from app import app; "
            "client = app.test_client(); "
            "assert client.get('/').status_code == 200; "
            "resp = client.get('/api/sensors'); "
            "assert resp.status_code == 200 and resp.is_json"
        ),
    ])


# Invoke Aider

def generate_code(task: str) -> int:

    read_args: list[str] = ["--read", str(CONTEXT)]
    for test_file in TEST_FILES:
        read_args.extend(["--read", test_file])

    return subprocess.run(
        [
            "aider",
            "--model", CODING_MODEL,
            "--edit-format", "whole",
            "--map-tokens", "0",
            "--no-analytics",
            "--no-auto-commits",
            "--no-dirty-commits",
            "--yes-always",
            *read_args,
            "--message", task,
            *SOURCE_FILES,
        ],
        check=False,
    ).returncode


# Main agent workflow

def main() -> None:

    if "--index" in sys.argv:

        build_knowledge()
        return

    code, status = run([
        "git", "status", "--porcelain"
    ])

    if code != 0 or status.strip():

        print("Start with a clean Git working tree.")
        return

    if not DATABASE.exists():

        build_knowledge()

    print("\nChecking existing project...")

    code, output = test_project()

    if code != 0:

        print("Fix existing errors before starting.")
        return

    task = input("\nEnter development task: ")

    if not task.strip():
        return

    print("\nRetrieving documentation...")

    retrieve(task)

    prompt = (
        task
        + f"\nMQTT broker: {MQTT_BROKER}:{MQTT_PORT}"
        + f"\nMQTT topics: {', '.join(MQTT_TOPICS)}"
        + "\nUse the retrieved documentation as reference."
        + "\nPreserve existing functionality."
        + "\nDo not modify the existing tests."
    )

    for attempt in range(1, MAX_ATTEMPTS + 1):

        print(f"\nAttempt {attempt}/{MAX_ATTEMPTS}")

        code = generate_code(prompt)

        if code != 0:

            print("Aider execution failed.")
            return

        code, output = test_project()

        if code == 0:

            print("\nAll automated checks passed.")
            break

        prompt = (
            task
            + "\nCorrect the following errors:\n"
            + output[-4000:]
            + "\nDo not modify the existing tests."
        )

    else:

        print("Maximum correction attempts reached.")
        print("Changes were not pushed to GitHub.")
        return

    run(["git", "diff", "--", *SOURCE_FILES])

    code, changes = run([
        "git", "status", "--porcelain"
    ])

    if code != 0 or not changes.strip():

        print("No changes to publish.")
        return

    answer = input(
        "\nCommit and push changes to GitHub? (y/n): "
    )

    if answer.lower() != "y":

        print("Changes remain local.")
        return

    commands = [
        ["git", "add", *SOURCE_FILES],
        ["git", "commit", "-m", "RAG agent: " + task],
        ["git", "push", "origin", "main"],
    ]

    for command in commands:

        code, output = run(command)

        if code != 0:

            print("Git operation failed.")
            return

    print("Code pushed successfully.")
    print("Jenkins will detect the repository update.")


if __name__ == "__main__":

    main()
