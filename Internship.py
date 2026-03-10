"""
Internship Agent
================
Searches for internships via SerpAPI and provides AI-powered career coaching
insights using OpenAI. Results are deduplicated and saved to a JSON file.

Usage:
    python internship_agent.py

Environment Variables (Api.env):
    SERPAPI_KEY    - Your SerpAPI key
    OPENAI_API_KEY - Your OpenAI API key
"""

import os
import re
import json
import logging
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Tuple

from dotenv import load_dotenv
from openai import OpenAI
from serpapi import GoogleSearch

# ---------------------------------------------------------------------------
"""
This block sets up the logging system for the entire script.
1. errors
2. warnings
3. normal progress updates
4. debugging information
"""
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,  #Sets the minimum log level to display — INFO and anything more serious (WARNING, ERROR, CRITICAL) will show, while DEBUG is ignored.
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s", #controls how each log line looks. The
    # placeholders mean: the timestamp,  the severity, file name, actual message you logged
    handlers=[logging.StreamHandler(sys.stdout)], # tells Python to send log info to my terminal.
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
@dataclass(frozen=True)    # a class for storing data without modification
class Config:
    serp_api_key: str
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    output_file: Path = Path("internships.json")
    max_jobs_for_ai: int = 20

    @classmethod  # method "from_env" belongs to the class "config"
    def from_env(cls) -> "Config":  #from_env method returns Config object
        """Load and validate configuration from environment variables."""
        load_dotenv(Path(__file__).parent / "Api.env") # Api.env key value pairs is loaded as environment variables
        # making them accessible via os.environ, or os.getenv

        serp_key = os.environ.get("SERPAPI_KEY", "").strip()
        openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

        # missing is a list comprehension, to check if the APIm keys ere loaded
        missing = [
            name for name, val in [
                ("SERPAPI_KEY", serp_key),
                ("OPENAI_API_KEY", openai_key),
            ] if not val # checks if there is no value
        ]
        if missing:
            raise EnvironmentError(
                f"Missing required environment variable(s): {', '.join(missing)}"
            )
        # return Config(serp_api_key=serp_key, openai_api_key=openai_key), cls means class
        return cls(serp_api_key=serp_key, openai_api_key=openai_key)


# ---------------------------------------------------------------------------
# Domain model
# ---------------------------------------------------------------------------
@dataclass
class JobListing:
    job_title: str
    company: str
    location: str
    description: str = ""
    apply_link: str = "N/A"
    source: str = "SerpAPI"

    #@property is a decorator which allows to define a method
    #that can be accessed like an attribute rather than a regular method
    #it doesn't require () to be called: job.summary instead of job.summary()

    @property
    # generates a unique key for a job listing that can be used
    # to identify and remove duplicates.
    def dedup_key(self) -> Tuple[str, str]:
        return (self.job_title.lower().strip(), self.company.lower().strip())


# ---------------------------------------------------------------------------
# Input validation
# This compiles a regular expression pattern that defines what
# characters are considered safe in user.
#\w: letters, digits, underscores.
#\s: whitespace (spaces, tabs)
# ,.\-/() : common punctuation characters.
# $ : the input must end here.
# + : there must be at least one character
# Maximum allowed length of 120 characters for the input.

# ---------------------------------------------------------------------------
_SAFE_INPUT_RE = re.compile(r"^[\w\s,.\-/()]+$")
_MAX_INPUT_LEN = 120

#This function validates and cleans a string input before it gets used in the program.
# The leading underscore _ in _sanitize signals it's a private/internal
# function not meant to be called from outside the module.
def _sanitize(value: str, label: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} must not be empty.")
    if len(value) > _MAX_INPUT_LEN:
        raise ValueError(f"{label} must be {_MAX_INPUT_LEN} characters or fewer.")
    if not _SAFE_INPUT_RE.match(value):
        raise ValueError(f"{label} contains disallowed characters.")
    return value


# ---------------------------------------------------------------------------
# SerpAPI search
# ---------------------------------------------------------------------------
def search_internships(
    config: Config, field: str, location: str, work_type: str
) -> List[JobListing]:
    """
    Query SerpAPI Google Jobs and return a list of JobListing objects.
    Bakes field, location, and work type into the search query for best results.
    """

    # Build a natural-language query that Google Jobs responds to well
    query = f"{field} internship {location}"

    params = {
        "engine": "google_jobs",
        "q": query,
        "hl": "en",
        "api_key": config.serp_api_key,
    }

    # Google Jobs has a native remote filter — use it when applicable
    if work_type.lower() == "remote":
        params["ltype"] = "1"  # This only shows remote jobs.
    # Insert the raw representation of the variable.
    logger.info("Sending SerpAPI request | query: %r | work_type: %r", query, work_type)

# Sends the request to SerpAPI and gets the response as a dictionary. Wrapped in a try/except
    # to catch any request failures cleanly.
    try:
        results = GoogleSearch(params).get_dict()
    except Exception as exc:
        raise RuntimeError(f"SerpAPI request failed: {exc}") from exc

    # Surface any API-level error returned in the response body
    if "error" in results:
        raise RuntimeError(f"SerpAPI returned an error: {results['error']}")

    raw_jobs = results.get("jobs_results", [])   # this is the dictionary key used to extract results from the SerpAPI
    # response, not a variable name.

    if not raw_jobs:
        logger.warning(
            "No jobs returned. Raw response keys: %s", list(results.keys())
        )
        return []

    listings = [
        JobListing(
            job_title=job.get("title", "N/A"),  # safely handles missing fields by defaulting to "N/A"
            company=job.get("company_name", "N/A"),  # truncates the description to 300 characters to
            # avoid overly long text
            location=job.get("location", "N/A"),
            description=job.get("description", "")[:300],
            apply_link=(
                job.get("apply_options", [{}])[0].get("link", "N/A")
                if job.get("apply_options") else "N/A"
            ),
        )
        for job in raw_jobs
        if isinstance(job, dict) #isinstance compares both job and dict if both have the same datatype
    ]

    logger.info("Fetched %d listing(s) from SerpAPI.", len(listings))
    return listings


# ---------------------------------------------------------------------------
# Deduplication: Removes duplicate job listings.
# ---------------------------------------------------------------------------
def deduplicate(listings: List[JobListing]) -> List[JobListing]:
    seen: set = set() # seen: stores keys of job listings as a set.
    #set automatically ignores duplicate values.
    unique: List[JobListing] = [] # contains jobs that have not been seen before
    for job in listings:
        key = job.dedup_key
        if key not in seen:
            seen.add(key)
            unique.append(job)
    removed = len(listings) - len(unique) #calculate how many job listings that were removed during the process.
    if removed:
        logger.info("Removed %d duplicate(s). %d unique listing(s) remain.", removed, len(unique))
    return unique


# ---------------------------------------------------------------------------
# AI analysis
# ---------------------------------------------------------------------------
def analyze_with_ai(
    config: Config, jobs: List[JobListing], field: str, location: str
) -> str:
    if not jobs:
        return "No listings to analyse."
    # this converts job listings into a format the AI can understand
    payload = [asdict(j) for j in jobs[: config.max_jobs_for_ai]]

    system_prompt = (
        "You are an expert career coach specialising in helping students and "
        "early-career professionals land internships. Be concise and specific."
    )
    user_prompt = (
        f"Here are {field} internship listings in {location}. "
        "Pick the top 3 most prestigious or relevant opportunities and explain "
        "briefly why each one stands out. Also give one actionable tip for applying.\n\n"
        f"Listings:\n{json.dumps(payload, indent=2)}"
        # json: python module that aids work with JSON data
        # .dumps() : convert list/dictionary to readable plain text
        # indent=2 : job listing becomes neatly formatted to make it readable
    )

    client = OpenAI(api_key=config.openai_api_key)
    try:
        response = client.chat.completions.create(
            model=config.openai_model,
            messages=[
                {"role": "system", "content": system_prompt}, # this is a background instruction to the AI
                {"role": "user", "content": user_prompt}, # this question is coming from the user.
            ],
            temperature=0.5, # controls how creative or random the AI response will be. 0-1, 0.5 is balanced
            max_tokens=900, # word limit to AI answer. 900: 600-700 words
        )
    except Exception as exc:
        raise RuntimeError(f"OpenAI request failed: {exc}") from exc

    return response.choices[0].message.content or "No response from AI."


# ---------------------------------------------------------------------------
# File Record. This creates a temporary file then it saves it content into
# the actual file after the result have been completely written into.
# ---------------------------------------------------------------------------
def save_results(listings: List[JobListing], path: Path) -> None:
    data = [asdict(j) for j in listings]
    tmp_path = path.with_suffix(".tmp")
    try:
        tmp_path.write_text(
            json.dumps(data, indent=4, ensure_ascii=False), encoding="utf-8"  #ensure_ascii allows non-English characters in the output
        )
        tmp_path.replace(path)
        logger.info("Saved %d listing(s) to %s", len(listings), path)
    except OSError as exc:
        logger.error("Failed to save results: %s", exc)
        tmp_path.unlink(missing_ok=True) # .unlink deletes the temp file after it has served it purpose
        raise # it passes the error that has happened to the main body so it can be handled.


# ---------------------------------------------------------------------------
# CLI User input
# ---------------------------------------------------------------------------
def collect_user_input() -> Tuple[str, str, str]:
    print("\n== Internship Search Agent ==\n")
    try:
        field = _sanitize(input("Field (e.g. AI, Cybersecurity, Finance): "), "Field")
        location = _sanitize(input("Location (e.g. New York, Lagos, London): "), "Location")
        work_type = _sanitize(input("Work type (Remote / Onsite / Hybrid): "), "Work type")
    except (EOFError, KeyboardInterrupt):
        print("\nInput cancelled.")
        sys.exit(0)
    return field, location, work_type


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> None:
    # Debug: confirm Api.env is being found and keys are loaded
    load_dotenv(Path(__file__).parent / "Api.env")
    serp_loaded = os.environ.get("SERPAPI_KEY", "NOT FOUND")
    openai_loaded = os.environ.get("OPENAI_API_KEY", "NOT FOUND")
    print(f"[DEBUG] SERPAPI_KEY loaded: {serp_loaded}")
    print(f"[DEBUG] OPENAI_API_KEY loaded: {openai_loaded}")

    # 1. Configuration
    try:
        config = Config.from_env()
    except EnvironmentError as exc:
        logger.critical("Configuration error: %s", exc)
        sys.exit(1) # 0: program finished successfully.
        # 1: program stopped due to an error, something went wrong.
        # 2: program stopped due to misuse, wrong commands were used.

    # 2. User input
    field, location, work_type = collect_user_input()

    # 3. Internship Search
    try:
        raw = search_internships(config, field, location, work_type)
    except RuntimeError as exc:
        logger.error("Search error: %s", exc)
        sys.exit(1)

    if not raw:
        print("\nNo internships found. Try a broader field or different location.")
        return

    # 4. Deduplicate & display
    clean = deduplicate(raw)
    print(f"\n Found {len(clean)} unique internship(s):\n")
    for i, job in enumerate(clean, 1):
        # enumerate: counts each item in a list & returns both the count and item together, it starts counting from 1
        print(f"  {i}. {job.job_title} - {job.company} ({job.location})")

    # 5. Save to file
    try:
        save_results(clean, config.output_file)
    except OSError:
        logger.warning("Could not save results to disk; continuing with analysis.")

    # 6. AI analysis
    print("\n--- AI Career Coach Analysis ---\n")
    try:
        insights = analyze_with_ai(config, clean, field, location)
    except RuntimeError as exc:
        logger.error("AI analysis failed: %s", exc)
        insights = "AI analysis unavailable."
    print(insights)


if __name__ == "__main__":
    main()