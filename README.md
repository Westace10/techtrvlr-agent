# Techtrvlr Agent

> An AI-powered content generation agent for creating tech and travel-focused social content for African audiences using an MCP-inspired architecture.

## Why this project matters

This project explores how AI can be used to generate timely, relevant, and engaging content for digital platforms. The focus is on combining real-time research, content generation, and image generation into a workflow that supports modern social media publishing.

## What I built

This repository contains an agent that:

- generates Instagram-style content around African tech and travel themes
- uses research inputs to make posts more current and grounded
- creates relevant hashtags and image prompts
- structures content generation as a modular, extensible workflow

## Engineering highlights

### 1. AI content workflow
The project demonstrates a practical content pipeline: research → generation → enrichment → publishing preparation.

### 2. Modular agent design
The implementation is organized around agent-like abstractions, making it easier to evolve the system into a more formal multi-agent or MCP-based workflow.

### 3. Product-minded AI development
The work focuses on usefulness and audience fit, not only technical novelty. The goal is to make content feel timely, polished, and suitable for social platforms.

## Skills this project showcases

This project highlights:

- Python backend development
- AI-assisted content generation
- prompt design and LLM integration
- async programming patterns
- creative product development with AI
- modular software design for content systems

## Architecture at a glance

The project is organized around core modules that support:

- content generation
- research-based context gathering
- image prompt creation
- content formatting and hashtag generation

## Getting started

### Prerequisites

- Python 3.11+
- OpenAI API access
- environment variables for configuration

### Install dependencies

```bash
uv sync
```

Or:

```bash
pip install -e .
```

### Configure environment variables

```bash
export OPENAI_API_KEY="your-openai-key"
```

### Run the agent

```bash
uv run python main.py
```

## What this project says about my approach

This repository reflects a strong interest in building AI products that are useful, expressive, and adapted to a specific audience and platform.
