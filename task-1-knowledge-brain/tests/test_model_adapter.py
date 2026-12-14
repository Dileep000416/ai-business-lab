
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

from model_adapter import (
    MockModelAdapter,
    get_model_adapter
)


# Test 1: Adapter selection
adapter = get_model_adapter("mock")

assert isinstance(adapter, MockModelAdapter)

print("Test 1 passed: Mock adapter selection")


# Test 2: Response generation
response = adapter.generate(
    system_prompt="Answer using supplied evidence.",
    user_prompt="How can I manage membership plans?"
)

assert isinstance(response, str)
assert len(response.strip()) > 0

print("Test 2 passed: Mock response generation")


# Test 3: Unsupported provider
try:
    get_model_adapter("unsupported")
    raise AssertionError("Unsupported provider was accepted")

except ValueError:
    print("Test 3 passed: Unsupported provider rejected")


print("\nAll model adapter tests passed.")
