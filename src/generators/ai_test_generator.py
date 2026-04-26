"""
src/generators/ai_test_generator.py

AI-assisted test case generator using the Anthropic Claude API.

Given an API endpoint description (URL, method, optional schema),
this module generates a ready-to-run pytest test file automatically.

Usage (CLI):
    python src/generators/ai_test_generator.py \
        --endpoint "https://jsonplaceholder.typicode.com/posts" \
        --method GET \
        --output tests/api/test_generated.py

Usage (Python):
    from src.generators.ai_test_generator import TestGenerator
    gen = TestGenerator()
    code = gen.generate(endpoint="https://...", method="GET")
    gen.save(code, "tests/api/test_generated.py")
"""

import os
import argparse
import anthropic
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """You are an expert QA automation engineer specializing in Python and pytest.

Your task is to generate a complete, ready-to-run pytest test file for a given REST API endpoint.

Rules:
- Use only `requests` and `pytest` (no other libraries except `jsonschema` if schema is given).
- Include tests for: happy path, edge cases, error responses (4xx), schema validation, response time.
- Use descriptive test names following the pattern: test_<action>_<expected_result>.
- Group tests in a class named after the endpoint.
- Add docstrings to each test explaining what it validates.
- Include a `BASE_URL` constant at the top.
- Make the file runnable with: pytest <filename> -v
- Output ONLY valid Python code. No markdown. No explanations. No backticks.
"""


class TestGenerator:
    """
    Generates pytest test cases for REST API endpoints using Claude.
    """

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY not set. "
                "Export it: export ANTHROPIC_API_KEY=your_key_here"
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def generate(
        self,
        endpoint: str,
        method: str = "GET",
        schema: str = None,
        description: str = None,
    ) -> str:
        """
        Generate a pytest test file for the given endpoint.

        Args:
            endpoint: Full URL of the endpoint (e.g. https://api.example.com/users)
            method: HTTP method (GET, POST, PUT, PATCH, DELETE)
            schema: Optional JSON schema string describing the response body
            description: Optional plain-English description of what the endpoint does

        Returns:
            String containing the generated Python test file content.
        """
        user_message = self._build_prompt(endpoint, method, schema, description)

        message = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        return message.content[0].text.strip()

    def save(self, code: str, output_path: str) -> str:
        """
        Save generated code to a file, creating directories as needed.

        Args:
            code: Python source code string to write
            output_path: Target file path (e.g. tests/api/test_generated.py)

        Returns:
            Absolute path of the saved file.
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code, encoding="utf-8")
        print(f"✅ Generated test file saved to: {path.resolve()}")
        return str(path.resolve())

    def generate_and_save(
        self,
        endpoint: str,
        method: str = "GET",
        schema: str = None,
        description: str = None,
        output_path: str = "tests/api/test_generated.py",
    ) -> str:
        """
        Convenience method: generate and immediately save.
        Returns the saved file path.
        """
        print(f"🤖 Generating tests for {method} {endpoint} ...")
        code = self.generate(endpoint, method, schema, description)
        return self.save(code, output_path)

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _build_prompt(
        self, endpoint: str, method: str, schema: str, description: str
    ) -> str:
        parts = [
            f"Generate a complete pytest test file for the following REST API endpoint:",
            f"",
            f"Endpoint: {endpoint}",
            f"HTTP Method: {method.upper()}",
        ]
        if description:
            parts.append(f"Description: {description}")
        if schema:
            parts.append(f"Response Schema: {schema}")
        parts += [
            f"",
            f"Generate comprehensive tests covering:",
            f"- Successful response (2xx status, correct content type)",
            f"- Schema/structure validation of the response body",
            f"- Edge cases and boundary conditions",
            f"- Error handling (e.g. invalid IDs, missing fields)",
            f"- Response time (should be under 3 seconds)",
        ]
        return "\n".join(parts)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="AI-powered pytest test generator using Claude API"
    )
    parser.add_argument(
        "--endpoint", required=True,
        help="Full URL of the API endpoint to test"
    )
    parser.add_argument(
        "--method", default="GET",
        choices=["GET", "POST", "PUT", "PATCH", "DELETE"],
        help="HTTP method (default: GET)"
    )
    parser.add_argument(
        "--schema", default=None,
        help="Optional JSON schema string for response validation"
    )
    parser.add_argument(
        "--description", default=None,
        help="Optional plain-English description of what the endpoint does"
    )
    parser.add_argument(
        "--output", default="tests/api/test_generated.py",
        help="Output file path (default: tests/api/test_generated.py)"
    )

    args = parser.parse_args()

    gen = TestGenerator()
    gen.generate_and_save(
        endpoint=args.endpoint,
        method=args.method,
        schema=args.schema,
        description=args.description,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()
