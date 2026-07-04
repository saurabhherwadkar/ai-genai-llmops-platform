"""Unit tests for the Prompt Registry."""

import pytest

from llmops_platform.prompts.registry import PromptRegistry


@pytest.fixture
def registry() -> PromptRegistry:
    """Create a fresh PromptRegistry."""
    return PromptRegistry()


class TestPromptRegistry:
    """Tests for Prompt Registry functionality."""

    def test_create_prompt(self, registry: PromptRegistry) -> None:
        """Test creating a new prompt."""
        record = registry.create_prompt(name="greeting", content="Hello {name}!", variables=["name"])
        assert record.name == "greeting"
        assert len(record.versions) == 1
        assert record.versions[0].version == 1
        assert record.versions[0].content == "Hello {name}!"

    def test_create_duplicate_raises(self, registry: PromptRegistry) -> None:
        """Test that creating a duplicate prompt raises ValueError."""
        registry.create_prompt(name="test", content="v1")
        with pytest.raises(ValueError, match="already exists"):
            registry.create_prompt(name="test", content="v2")

    def test_update_prompt_creates_new_version(self, registry: PromptRegistry) -> None:
        """Test that updating creates a new version."""
        registry.create_prompt(name="qa", content="Q: {question}\nA:")
        version = registry.update_prompt(name="qa", content="Question: {question}\nAnswer:", changelog="Improved format")
        assert version.version == 2
        assert "Question:" in version.content

    def test_get_prompt_by_environment(self, registry: PromptRegistry) -> None:
        """Test getting prompt for specific environment."""
        registry.create_prompt(name="sys", content="v1 content")
        registry.update_prompt(name="sys", content="v2 content")
        # Dev should point to v2 (auto-promoted), prod still v1
        dev_version = registry.get_prompt("sys", "dev")
        prod_version = registry.get_prompt("sys", "prod")
        assert dev_version.version == 2
        assert prod_version.version == 1

    def test_promote_between_environments(self, registry: PromptRegistry) -> None:
        """Test promoting a prompt from dev to prod."""
        registry.create_prompt(name="prompt", content="v1")
        registry.update_prompt(name="prompt", content="v2")
        registry.promote("prompt", "dev", "prod")
        prod = registry.get_prompt("prompt", "prod")
        assert prod.version == 2

    def test_diff_between_versions(self, registry: PromptRegistry) -> None:
        """Test generating diff between versions."""
        registry.create_prompt(name="diff_test", content="Line one\nLine two")
        registry.update_prompt(name="diff_test", content="Line one\nLine three")
        diff = registry.diff("diff_test", 1, 2)
        assert "-Line two" in diff or "Line three" in diff

    def test_list_prompts(self, registry: PromptRegistry) -> None:
        """Test listing all prompts."""
        registry.create_prompt(name="a", content="a")
        registry.create_prompt(name="b", content="b")
        prompts = registry.list_prompts()
        assert len(prompts) == 2

    def test_get_nonexistent_returns_none(self, registry: PromptRegistry) -> None:
        """Test that getting a nonexistent prompt returns None."""
        assert registry.get_prompt("nonexistent") is None
