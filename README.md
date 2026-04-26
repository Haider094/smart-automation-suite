# Smart Automation Suite

A Python automation framework covering REST API testing, Web UI automation, and RPA-style workflows — built with pytest and Robot Framework.

## Project Structure

```
smart-automation-suite/
├── tests/
│   ├── api/            # REST API tests (pytest + requests)
│   ├── web/            # Web UI tests (pytest + Selenium)
│   └── rpa/            # RPA workflow tests (pytest)
├── robot/              # Robot Framework suites
├── src/
│   ├── generators/     # AI-assisted test generator (Claude API)
│   └── reporters/      # HTML report builder
├── reports/            # Auto-generated reports
├── conftest.py         # Shared pytest fixtures
└── requirements.txt
```

## Quick Start

```bash
# 1. Clone and enter the project
git clone https://github.com/Haider094/smart-automation-suite.git
cd smart-automation-suite

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt
```

> **Python 3.14+ note:** `rpaframework` is not yet compatible with Python 3.14. The Robot Framework RPA suites require Python ≤ 3.13.

## Running Tests

```bash
# All pytest suites (API + Web + RPA)
pytest tests/ -v --html=reports/pytest_report.html

# Individual suites
pytest tests/api/ -v
pytest tests/web/ -v
pytest tests/rpa/ -v
```

```bash
# Robot Framework suites
robot --outputdir reports/robot robot/
```

## AI Test Generation

Requires an Anthropic API key:

```bash
export ANTHROPIC_API_KEY=your_key_here

python src/generators/ai_test_generator.py \
  --endpoint "https://jsonplaceholder.typicode.com/users" \
  --method GET \
  --output tests/api/test_generated.py
```

## Test Targets

| Suite | Target |
|---|---|
| API | [JSONPlaceholder](https://jsonplaceholder.typicode.com) |
| Web UI | [Books to Scrape](https://books.toscrape.com) |
| RPA | Local CSV file processing |

## CI/CD

GitHub Actions runs on every push — installs dependencies, runs all suites, and uploads HTML reports as artifacts. See `.github/workflows/ci.yml`.

## Tech Stack

- Python 3.10+, pytest, requests, jsonschema
- Selenium WebDriver (Chrome headless), webdriver-manager
- Robot Framework, SeleniumLibrary
- Anthropic Claude API, Faker, pytest-html

## License

MIT
