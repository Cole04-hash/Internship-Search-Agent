# Internship-Search-Agent
# 🎓 Internship Search Agent

An AI-powered command line tool that searches for internships using **SerpAPI** and provides personalised career advice using **OpenAI**. Simply enter your field, location, and preferred work type — the agent does the rest.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Error Handling](#error-handling)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

The Internship Search Agent is a Python command line application that automates the process of finding internships. It fetches real job listings from Google Jobs via SerpAPI, removes duplicate results, saves them to a local file, and then uses OpenAI to act as a career coach — identifying the top opportunities and giving you actionable advice on how to apply.

---

## Features

- 🔍 **Live job search** — fetches real internship listings from Google Jobs via SerpAPI
- 🧹 **Automatic deduplication** — removes duplicate listings so you never see the same job twice
- 🤖 **AI career coaching** — uses OpenAI to identify the top 3 opportunities and give application tips
- 💾 **Safe file saving** — saves results to a JSON file using a crash-safe writing method
- ✅ **Input validation** — sanitizes and validates all user input before processing
- 🌍 **Multi-language support** — handles job listings with non-English characters correctly
- ⚠️ **Graceful error handling** — handles failures at every step without crashing

---

## Requirements

- Python 3.8 or higher
- A [SerpAPI](https://serpapi.com) account and API key
- An [OpenAI](https://platform.openai.com) account and API key
- The following Python packages:
  - `openai`
  - `google-search-results`
  - `python-dotenv`

---

## Installation

**1. Clone the repository:**
```bash
git clone https://github.com/yourusername/internship-search-agent.git
cd internship-search-agent
```

**2. Create a virtual environment:**
```bash
python -m venv venv
source venv/bin/activate        # On Mac/Linux
venv\Scripts\activate           # On Windows
```

**3. Install the required packages:**
```bash
pip install openai google-search-results python-dotenv
```

---

## Configuration

**1. Create an `Api.env` file** in the same folder as the script:
```
SERPAPI_KEY=your_serpapi_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

**2. Replace the placeholder values** with your actual API keys:
- Get your SerpAPI key from [serpapi.com](https://serpapi.com/manage-api-key)
- Get your OpenAI key from [platform.openai.com](https://platform.openai.com/api-keys)

> ⚠️ **Important:** Never share your `Api.env` file or commit it to GitHub. Add it to your `.gitignore` file to keep your API keys private.

**3. Add `Api.env` to your `.gitignore`:**
```
Api.env
```

---

## Usage

**Run the script directly from the terminal:**
```bash
python agent.py
```

**You will be prompted to enter three things:**
```
=== Internship Search Agent ===

Field (e.g. AI, Cybersecurity, Finance): AI
Location (e.g. New York, Lagos, London): Lagos
Work type (Remote / Onsite / Hybrid): Remote
```

**The agent will then:**
1. Search for matching internships on Google Jobs
2. Remove any duplicate listings
3. Display a numbered list of unique results
4. Save the results to a `results.json` file
5. Print AI-powered career coach analysis

**Example output:**
```
Found 5 unique internship(s):

  1. AI Research Intern - Google (Lagos)
  2. Machine Learning Intern - Microsoft (Remote)
  3. Data Science Intern - Meta (Lagos)
  4. NLP Intern - Amazon (Remote)
  5. AI Engineer Intern - IBM (Lagos)

--- AI Career Coach Analysis ---

Here are the top 3 opportunities I recommend...
```

---

## Project Structure

```
internship-search-agent/
│
├── agent.py          # Main application file
├── Api.env           # Your API keys (never commit this)
├── results.json      # Saved job listings (auto-generated)
└── README.md         # This documentation file
```

---

## How It Works

The application runs through six steps in order:

```
1. CONFIGURATION
   Loads and validates API keys from Api.env
            ↓
2. USER INPUT
   Collects and sanitizes field, location, and work type
            ↓
3. SEARCH
   Queries SerpAPI Google Jobs with the user's preferences
            ↓
4. DEDUPLICATION
   Removes duplicate listings using normalized job title and company name
            ↓
5. SAVE
   Writes unique listings to results.json using safe atomic file writing
            ↓
6. AI ANALYSIS
   Sends listings to OpenAI and displays top 3 picks with application tips
```

### Input Validation

All user input is validated before use. The following rules apply:
- Input must not be **empty**
- Input must be **120 characters or fewer**
- Input may only contain **letters, numbers, spaces, and common punctuation** ( `,` `.` `-` `/` `(` `)` )

### Deduplication

Two job listings are considered duplicates if they share the same **job title** and **company name** after converting both to lowercase and removing extra spaces.

### Safe File Writing

Results are saved using a two-step process to prevent data corruption:
1. Data is first written to a temporary file (`results.tmp`)

This ensures the final file is never left half-written if the program crashes.

---

## Error Handling

The agent handles errors at every step:

| Step | Error Type | What Happens |
|---|---|---|
| Configuration | `EnvironmentError` | Logs critical error and exits |
| Search | `RuntimeError` | Logs error and exits |
| Save | `OSError` | Logs warning and continues |
| AI Analysis | `RuntimeError` | Logs error and shows fallback message |

---

## Contributing

Contributions are welcome. To contribute:

1. Fork the repository
2. Create a new branch (`git checkout -b feature/your-feature-name`)
3. Make your changes
4. Commit your changes (`git commit -m "Add your message here"`)
5. Push to the branch (`git push origin feature/your-feature-name`)
6. Open a Pull Request

Please make sure your code is clean, well commented, and tested before submitting.

---

## License

This project is licensed under the MIT License. You are free to use, modify, and distribute this code for personal or commercial purposes.

---

> Built using Python, SerpAPI, and OpenAI.

