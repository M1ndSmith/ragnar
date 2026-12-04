# RAGnar

![RAGnar](assets/ragnar-logo.jpg)

> A signed-in user uploads a file, and the API searches that file and streams an answer.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## Quick Start

From the `ragnar` directory, fill in `.env.development`, start the API stack, then start the desk.

```bash
cd ragnar
cp .env.example .env.development
```

In `.env.development`, set `JWT_SECRET_KEY` to a long random string and set one of `GROQ_API_KEY`, `NVIDIA_API_KEY`, or `OPENAI_API_KEY`. If all three stay empty, the API uses Ollama at `http://localhost:11434`.

```bash
make docker-up
make docker-migrate
cd web
npm install
npm run dev
```

`make docker-up` starts Postgres, Qdrant, Valkey, MiniStack, and the API. The app service depends on the three data stores. The desk uses Postgres, Qdrant, and Valkey. MiniStack is the local AWS emulator on `127.0.0.1:4566`. [`terraform apply`](terraform/README.md) in `terraform/` creates objects there, and the API does not call them. Open the desk at `http://127.0.0.1:3000` and the API docs at `http://127.0.0.1:8000/docs`.

## Features

* **Accounts and sessions** — Register, sign in, and keep separate chat threads.
* **File search** — An upload is converted to Markdown, split into chunks, and stored for that account. The limit is 20 MB.
* **Streamed answers** — The reply is streamed and can search the files that account uploaded.
* **Provider detection** — Chat uses the first set key among Groq, NVIDIA, and OpenAI, and otherwise uses Ollama. Embeddings use NVIDIA, then OpenAI, and otherwise Ollama. Groq is never the embedding host.
* **Config split** — Limits and model overrides live in `config.yaml`. Secrets and addresses stay in the env file. A non-empty env value wins.

## Demo

Sign in.

![Sign in](assets/login-sign-in.png)

Create an account.

![Create account](assets/login-create-account.png)

A new session, with the composer open.

![Session open](assets/desk-signed-in.png)

`field-guide.md` indexed as 4 chunks, and `keyboard-shortcuts-linux.pdf` indexed as 10 chunks.

![Files indexed](assets/desk-upload.png)

The desk quotes the beacon code from the field guide, then the Command Palette shortcut from the PDF: Ctrl+Shift+P and F1.

![Beacon code and Command Palette](assets/desk-chat.png)

## Prerequisites

* **Python** — `3.13`
* **uv** — Installs the API dependencies
* **Docker** — Docker Compose runs Postgres, Qdrant, Valkey, MiniStack, and the API
* **Node.js** — `20` or newer, for the desk in `web/`
* **Model access** — One of `GROQ_API_KEY`, `NVIDIA_API_KEY`, or `OPENAI_API_KEY` in `.env.development`, or a local Ollama server

## Configuration

`make docker-up` reads `.env.development`. Copy [.env.example](.env.example) and replace the JWT placeholder. Limits, log level, and optional model ids are in [config.yaml](config.yaml).

| Variable | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `APP_ENV` | String | `development` | Which `config.yaml` section to load |
| `GROQ_API_KEY` | String | empty | Groq key. First choice for chat |
| `NVIDIA_API_KEY` | String | empty | NVIDIA key. Chat if Groq is unset; first choice for embeddings |
| `OPENAI_API_KEY` | String | empty | OpenAI key. Chat if Groq and NVIDIA are unset; embeddings if NVIDIA is unset |
| `OLLAMA_BASE_URL` | String | `http://localhost:11434` | Ollama host when no hosted key is set for that pass |
| `JWT_SECRET_KEY` | String | none | Required signing secret. The placeholder in the example file is rejected |
| `POSTGRES_HOST` | String | `db` | Postgres host. Compose overrides this to `db` inside the API container |
| `POSTGRES_PORT` | Number | `5432` | Postgres port |
| `POSTGRES_DB` | String | `mydb` | Database name |
| `POSTGRES_USER` | String | `myuser` | Database user |
| `POSTGRES_PASSWORD` | String | `mypassword` | Database password |
| `QDRANT_URL` | String | `http://localhost:6333` | Qdrant address. Compose sets `http://qdrant:6333` inside the API container |
| `ALLOWED_ORIGINS` | String | `http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000` | Browsers allowed to call the API |

## Running Tests

This repo has no pytest suite and no coverage script. CI runs the checks below.

```bash
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

`make check` runs the Ruff lint and Pyright. It does not run the format check.

## Contributing

1. Fork the project
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

Distributed under the **MIT License**. See `LICENSE` for more information.
