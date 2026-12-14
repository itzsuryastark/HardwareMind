# HardwareMind

**A Local Linux Hardware Assistant Powered by Ollama and Qwen3**

HardwareMind is a command-line hardware assistant that detects system hardware information and answers questions about the machine using a locally running Large Language Model (LLM).

It combines Python-based hardware detection, structured data validation, and LLM-powered tool calling to provide an interactive way to understand your computer's hardware.

The application runs locally and retrieves hardware information directly from Linux system utilities.

## Features

- **CPU Monitoring:** Detects CPU model, architecture, cores, threads, frequency, and cache information.
- **Memory Monitoring:** Retrieves total, used, free, shared, and available system memory.
- **GPU Monitoring:** Detects NVIDIA GPU information, including model, total VRAM, used VRAM, free VRAM, driver version, temperature, and utilization.
- **Storage Detection:** Identifies physical storage devices and their properties while excluding zram devices and filtering out partitions in the hardware tool.
- **AI-Powered Questions:** Ask natural-language questions about your computer.
- **Local LLM Integration:** Uses Ollama with Qwen3 to process questions locally.
- **Tool Calling:** Allows the LLM to request information through explicitly registered hardware tools.
- **Structured Validation:** Uses Pydantic models to validate collected hardware information.
- **Error Handling:** Handles unavailable hardware utilities, malformed responses, and Ollama connection failures.
- **Command Execution Restrictions:** Uses an allowlist of approved Linux commands, fixed arguments, execution timeouts, and disables shell execution.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Typer | Command-line interface |
| Rich | Terminal formatting and tables |
| Pydantic | Hardware data validation |
| Ollama | Local LLM runtime |
| Qwen3 8B | Language model |
| HTTPX | Communication with Ollama API |
| Pytest | Automated testing |

## Architecture

HardwareMind follows a modular architecture that separates hardware detection, data validation, tool execution, and language-model interaction.

```mermaid
flowchart TD
    A[User] --> B[Typer CLI]
    B --> C{User Command}
    C -->|hardware| D[Hardware Collector]
    C -->|ask| E[AI Agent]

    D --> F[CPU / Memory / GPU / Storage]
    F --> G[Linux System Utilities]
    D --> H[Pydantic Schemas]

    E --> I[Ollama Client]
    I --> J[Qwen3 8B]
    J -->|Tool Calls| K[Hardware Tools]
    K --> F
    K --> L[Tool Results]
    L --> E

    H --> M[Hardware Snapshot]
    E --> N[AI Response]
    M --> O[Rich Terminal Output]
    N --> O
```

### Request Flow

**Hardware information command**

1. The user runs the `hardware` command.
2. The hardware collector invokes the CPU, memory, GPU, and storage detectors.
3. Each detector retrieves information using approved Linux utilities.
4. Pydantic validates the collected information.
5. Rich displays the hardware snapshot in the terminal.

**AI question command**

1. The user submits a natural-language question.
2. The AI agent sends the question and available tool definitions to Ollama.
3. Qwen3 determines which hardware information is required.
4. The agent executes approved hardware tools when requested.
5. Tool results are returned to the model.
6. The model generates a natural-language answer.

## Project Structure

```text
HardwareMind/
│
├── app/
│   ├── core/
│   │   └── command.py
│   │
│   ├── hardware/
│   │   ├── cpu.py
│   │   ├── memory.py
│   │   ├── gpu.py
│   │   ├── storage.py
│   │   └── collector.py
│   │
│   ├── schemas/
│   │   └── hardware.py
│   │
│   ├── tools/
│   │   └── hardware_tools.py
│   │
│   ├── llm/
│   │   ├── ollama_client.py
│   │   └── agent.py
│   │
│   └── main.py
│
├── tests/
│   ├── test_agent.py
│   ├── test_cli.py
│   ├── test_collector.py
│   ├── test_hardware.py
│   ├── test_ollama_client.py
│   ├── test_schemas.py
│   └── test_test_command.py
│
├── docs/
├── pytest.ini
└── README.md
```

## Prerequisites

Before installing HardwareMind, ensure you have:

- Linux operating system.
- Python 3.10 or later.
- pip and Python virtual environment support.
- Ollama installed and running.
- Qwen3 8B model downloaded through Ollama.

### Hardware Detection Utilities

HardwareMind uses the following Linux utilities:

| Utility | Purpose |
|---|---|
| `lscpu` | CPU information |
| `free` | Memory information |
| `lsblk` | Storage information |
| `nvidia-smi` | NVIDIA GPU information |

NVIDIA GPU monitoring requires compatible NVIDIA drivers and `nvidia-smi`. GPU information may be unavailable on systems without the required utility.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/itzsuryastark/HardwareMind
cd HardwareMind
```

Replace the placeholder with your actual GitHub repository URL.

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Install and configure Ollama

Install Ollama using the instructions for your Linux distribution:

https://ollama.com/download

Download the Qwen3 8B model:

```bash
ollama pull qwen3:8b
```

Ensure the Ollama service is running before using the AI assistant.

You can verify the installed model with:

```bash
ollama list
```

## Usage

Run all commands from the project root with the virtual environment activated.

### Display available commands

```bash
python -m app.main --help
```

### Display hardware information

```bash
python -m app.main hardware
```

### Ask a hardware question

```bash
python -m app.main ask "What CPU does my computer have?"
```

Other example questions:

```bash
python -m app.main ask "How much RAM is available?"
```

```bash
python -m app.main ask "How much total, used, and free VRAM does my GPU have?"
```

```bash
python -m app.main ask "Is my GPU memory almost full?"
```

```bash
python -m app.main ask "List my physical storage devices."
```

## Testing

HardwareMind uses Pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -v
```

The tests cover:

- Hardware detection and parsing.
- Pydantic schema validation.
- Hardware collection and error handling.
- AI agent behavior and tool execution.
- Ollama API communication.
- CLI commands and output.
- Approved command execution restrictions.

## Security Considerations

HardwareMind implements several safeguards around system command execution:

- Only explicitly approved commands can be executed.
- Command arguments are predefined by the application.
- Arbitrary user-supplied shell commands are not accepted.
- Subprocess execution uses `shell=False`.
- Command execution has configurable timeouts with validation.

The AI agent can only access hardware information through registered hardware tools.

**Security note:** These controls restrict application-level command execution. They do not constitute a complete operating-system security sandbox.

## Limitations

- Designed primarily for Linux systems.
- NVIDIA GPU monitoring depends on `nvidia-smi` and compatible drivers.
- Hardware readings represent snapshots and may change between queries.
- AI-powered question answering requires Ollama and the configured Qwen3 model.
- The application currently focuses on hardware detection and informational questions rather than hardware control or configuration.

## Future Improvements

Potential future enhancements include:

- Support for AMD and Intel GPU monitoring.
- More detailed storage health information.
- Hardware usage history and monitoring.
- Additional hardware diagnostics.
- Expanded hardware comparison and recommendation capabilities.

## License

This project is currently a personal assessment project. Add a license if you decide to distribute it publicly.
