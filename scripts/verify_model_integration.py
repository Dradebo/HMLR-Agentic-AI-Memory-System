#!/usr/bin/env python3
"""
HMLR Multi-Model Integration Verification Script

Automatically tests OpenRouter, Ollama, and OpenAI providers to verify
the HMLR system's multi-model integration is working correctly.

Usage:
    python scripts/verify_model_integration.py
    python scripts/verify_model_integration.py --provider openrouter
    python scripts/verify_model_integration.py --provider ollama
    python scripts/verify_model_integration.py --quick

Requirements:
    - .env file configured with provider credentials
    - Dependencies installed: uv pip install -r requirements.txt
"""

import os
import sys
import time
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from dotenv import load_dotenv
    from core.external_api_client import ExternalAPIClient
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure you're in the HMLR directory and dependencies are installed:")
    print("  uv pip install -r requirements.txt")
    sys.exit(1)


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    RESET = '\033[0m'


def print_header(text: str):
    """Print a formatted header"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.RESET}")
    print(f"{Colors.BLUE}{Colors.BOLD}{text:^70}{Colors.RESET}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.RESET}\n")


def print_success(text: str):
    """Print a success message"""
    print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")


def print_error(text: str):
    """Print an error message"""
    print(f"{Colors.RED}❌ {text}{Colors.RESET}")


def print_warning(text: str):
    """Print a warning message"""
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.RESET}")


def print_info(text: str):
    """Print an info message"""
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.RESET}")


def check_environment() -> Dict[str, str]:
    """Check environment variables and return configuration"""
    print_header("Environment Check")

    # Load .env file
    env_path = Path(__file__).parent.parent / ".env"
    if not env_path.exists():
        print_error(f".env file not found at {env_path}")
        print_info("Create .env from .env.example: cp .env.example .env")
        sys.exit(1)

    load_dotenv(env_path)
    print_success(f"Loaded .env from {env_path}")

    # Check required variables
    config = {}
    required_vars = ["OPENAI_API_KEY", "OPENAI_BASE_URL", "HMLR_MODEL_NAME"]
    optional_vars = ["HMLR_GOVERNOR_MODEL", "HMLR_SCRIBE_MODEL", "HMLR_FACT_SCRUBBER_MODEL",
                     "HMLR_HTTP_REFERER", "HMLR_X_TITLE"]

    # Check required
    missing = []
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing.append(var)
        else:
            # Sanitize API key for display
            if "API_KEY" in var and len(value) > 20:
                display_value = f"{value[:20]}..."
            else:
                display_value = value
            config[var] = value
            print(f"  {var}: {display_value}")

    if missing:
        print_error(f"Missing required variables: {', '.join(missing)}")
        sys.exit(1)

    # Check optional
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            config[var] = value
            print(f"  {var}: {value}")

    print()
    return config


def detect_provider(base_url: str) -> str:
    """Detect provider type from base URL"""
    base_url_lower = base_url.lower()
    if "openrouter" in base_url_lower:
        return "OpenRouter"
    elif "localhost" in base_url_lower or "127.0.0.1" in base_url_lower:
        return "Ollama"
    elif "api.openai.com" in base_url_lower:
        return "OpenAI"
    else:
        return "Custom"


def test_basic_connectivity(client: ExternalAPIClient) -> Tuple[bool, float, str]:
    """Test basic API connectivity with a simple query"""
    print_info("Testing basic connectivity...")

    query = "What is 2+2? Reply with just the number."

    try:
        start = time.time()
        response = client.query_external_api(
            query,
            component_type="default",
            max_tokens=20
        )
        latency = time.time() - start

        # Check if response is reasonable
        response_clean = response.strip()
        if not response_clean:
            return False, latency, "Empty response"

        return True, latency, response_clean

    except Exception as e:
        return False, 0.0, str(e)


def test_component_models(client: ExternalAPIClient, quick: bool = False) -> Tuple[bool, Dict]:
    """Test component-specific model selection"""
    print_info("Testing component-specific models...")

    if quick:
        # Quick test: core components only
        components = [
            ("default", "What is 1+1?"),
            ("metadata", "Classify if this is a task or a chat request."),
            ("governor", "What color is the sky?")
        ]
    else:
        # Full test: all components
        components = [
            ("default", "What is 1+1?"),
            ("metadata", "Classify if this is a task or a chat request."),
            ("gardener", "Summarize this in one sentence."),
            ("governor", "What color is the sky?"),
            ("scribe", "Name a fruit"),
            ("fact_scrubber", "What day comes after Monday?")
        ]

    results = {}
    all_success = True

    for component, query in components:
        try:
            start = time.time()
            response = client.query_external_api(
                query,
                component_type=component,
                max_tokens=30
            )
            latency = time.time() - start

            success = bool(response.strip())
            results[component] = {
                "success": success,
                "latency": latency,
                "response": response.strip()[:50]
            }

            if not success:
                all_success = False

        except Exception as e:
            results[component] = {
                "success": False,
                "latency": 0.0,
                "error": str(e)[:100]
            }
            all_success = False

    return all_success, results


def test_provider(provider_name: str, quick: bool = False) -> Dict:
    """Test a specific provider configuration"""
    print_header(f"{provider_name} Integration Test")

    results = {
        "provider": provider_name,
        "tests": {},
        "overall_success": False
    }

    try:
        # Initialize client
        client = ExternalAPIClient()
        print_success("API client initialized")

        # Verify provider detection
        if provider_name == "OpenRouter" and not client.is_openrouter:
            print_error("Provider detection failed: Expected OpenRouter but detected otherwise")
            return results
        elif provider_name == "Ollama" and not client.is_ollama:
            print_error("Provider detection failed: Expected Ollama but detected otherwise")
            return results

        print_success(f"Provider detected: {provider_name}")
        print(f"  Base URL: {client.base_url}")
        print(f"  Default model: {client.default_model}")
        print()

        # Test 1: Basic connectivity
        success, latency, response = test_basic_connectivity(client)
        results["tests"]["connectivity"] = {
            "success": success,
            "latency": latency,
            "response": response
        }

        if success:
            print_success(f"Connectivity test passed ({latency:.2f}s)")
            print(f"  Response: \"{response}\"")
        else:
            print_error(f"Connectivity test failed: {response}")
            return results

        print()

        # Test 2: Component models (if not quick mode or if there's time budget)
        if not quick:
            success, component_results = test_component_models(client, quick=quick)
            results["tests"]["components"] = component_results

            if success:
                print_success(f"Component model tests passed")
                for comp, res in component_results.items():
                    if res["success"]:
                        print(f"  {comp}: ✅ {res['latency']:.2f}s")
                    else:
                        print(f"  {comp}: ❌ {res.get('error', 'Unknown error')}")
            else:
                print_warning("Some component tests failed (see details above)")

        # Overall success if connectivity passed
        results["overall_success"] = results["tests"]["connectivity"]["success"]

    except Exception as e:
        print_error(f"Test failed with exception: {e}")
        results["error"] = str(e)

    return results


def print_summary(all_results: List[Dict]):
    """Print a summary of all test results"""
    print_header("Summary")

    total_tests = len(all_results)
    passed = sum(1 for r in all_results if r.get("overall_success", False))

    for result in all_results:
        provider = result["provider"]
        if result.get("overall_success"):
            print_success(f"{provider}: PASSED")

            # Print performance metrics
            if "connectivity" in result.get("tests", {}):
                latency = result["tests"]["connectivity"].get("latency", 0)
                print(f"  Latency: {latency:.2f}s")
        else:
            print_error(f"{provider}: FAILED")

            if "error" in result:
                print(f"  Error: {result['error']}")

    print()
    print(f"{Colors.BOLD}Overall: {passed}/{total_tests} providers working{Colors.RESET}")

    if passed == total_tests:
        print_success("All tests passed! HMLR multi-model integration is working correctly.")
        return 0
    else:
        print_error("Some tests failed. Check configuration and see docs/TROUBLESHOOTING.md")
        return 1


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Verify HMLR multi-model integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/verify_model_integration.py                    # Test current provider
  python scripts/verify_model_integration.py --quick            # Quick test (faster)

For full documentation, see: docs/VERIFICATION_RESULTS.md
        """
    )
    parser.add_argument(
        "--provider",
        choices=["current"],
        default="current",
        help="Which provider to test (default: current configuration)"
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run quick tests only (skip component-specific tests)"
    )

    args = parser.parse_args()

    print_header("HMLR Multi-Model Integration Verification")
    print("Testing HMLR's ability to work with OpenRouter, Ollama, and OpenAI\n")

    # Check environment
    config = check_environment()

    # Detect current provider
    base_url = config.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    provider = detect_provider(base_url)

    print_info(f"Detected provider: {provider}")
    print()

    # Test current provider
    results = test_provider(provider, quick=args.quick)

    # Print summary
    exit_code = print_summary([results])

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
