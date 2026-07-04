"""
Prompt Registry with version control, diff tracking, and environment aliases.

Manages prompt templates with full version history, allowing promotion
between dev, staging, and production environments.
"""

import difflib
from datetime import datetime, timezone

from llmops_platform.models.schemas import PromptRecord, PromptVersion
from llmops_platform.utils.logger import get_logger

# Initialize logger
logger = get_logger(__name__)


class PromptRegistry:
    """
    Version-controlled prompt registry with environment aliases.

    Stores prompts with full version history and allows promoting
    specific versions to different environments (dev/staging/prod).
    """

    def __init__(self) -> None:
        """Initialize the prompt registry with in-memory storage."""
        # In-memory storage (production would use a database)
        self._prompts: dict[str, PromptRecord] = {}

    def create_prompt(
        self, name: str, content: str, system_message: str = "", description: str = "",
        variables: list[str] | None = None, author: str = "system"
    ) -> PromptRecord:
        """
        Create a new prompt with an initial version.

        Args:
            name: Unique prompt identifier.
            content: Prompt template content.
            system_message: Optional system message.
            description: Prompt description.
            variables: Template variable names.
            author: Who created this prompt.

        Returns:
            The created PromptRecord.
        """
        if name in self._prompts:
            raise ValueError(f"Prompt '{name}' already exists. Use update_prompt instead.")

        # Create initial version
        version = PromptVersion(
            version=1,
            content=content,
            system_message=system_message,
            variables=variables or [],
            created_at=datetime.now(timezone.utc),
            author=author,
            changelog="Initial version",
        )

        # Create the prompt record
        record = PromptRecord(
            name=name,
            description=description,
            versions=[version],
            environment_aliases={"dev": 1, "staging": 1, "prod": 1},
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        self._prompts[name] = record
        logger.info("prompt_created", name=name, version=1)
        return record

    def update_prompt(
        self, name: str, content: str, system_message: str | None = None,
        variables: list[str] | None = None, author: str = "system", changelog: str = ""
    ) -> PromptVersion:
        """
        Create a new version of an existing prompt.

        Args:
            name: Prompt identifier to update.
            content: New prompt content.
            system_message: Updated system message (None keeps existing).
            variables: Updated variables (None keeps existing).
            author: Who made this update.
            changelog: Description of changes.

        Returns:
            The new PromptVersion created.
        """
        if name not in self._prompts:
            raise ValueError(f"Prompt '{name}' not found.")

        record = self._prompts[name]
        # Get the latest version for defaults
        latest = record.versions[-1]
        new_version_num = latest.version + 1

        # Create new version
        version = PromptVersion(
            version=new_version_num,
            content=content,
            system_message=system_message if system_message is not None else latest.system_message,
            variables=variables if variables is not None else latest.variables,
            created_at=datetime.now(timezone.utc),
            author=author,
            changelog=changelog,
        )

        record.versions.append(version)
        record.updated_at = datetime.now(timezone.utc)
        # Auto-promote to dev
        record.environment_aliases["dev"] = new_version_num

        logger.info("prompt_updated", name=name, version=new_version_num)
        return version

    def get_prompt(self, name: str, environment: str = "dev") -> PromptVersion | None:
        """
        Get the prompt version active in the specified environment.

        Args:
            name: Prompt identifier.
            environment: Environment alias (dev/staging/prod).

        Returns:
            The PromptVersion for the environment, or None if not found.
        """
        if name not in self._prompts:
            return None

        record = self._prompts[name]
        version_num = record.environment_aliases.get(environment)
        if version_num is None:
            return None

        # Find the version by number
        for version in record.versions:
            if version.version == version_num:
                return version
        return None

    def promote(self, name: str, from_env: str, to_env: str) -> int:
        """
        Promote a prompt version from one environment to another.

        Args:
            name: Prompt identifier.
            from_env: Source environment.
            to_env: Target environment.

        Returns:
            The version number that was promoted.
        """
        if name not in self._prompts:
            raise ValueError(f"Prompt '{name}' not found.")

        record = self._prompts[name]
        version_num = record.environment_aliases.get(from_env)
        if version_num is None:
            raise ValueError(f"No version set for environment '{from_env}'.")

        record.environment_aliases[to_env] = version_num
        record.updated_at = datetime.now(timezone.utc)

        logger.info("prompt_promoted", name=name, version=version_num, from_env=from_env, to_env=to_env)
        return version_num

    def diff(self, name: str, version_a: int, version_b: int) -> str:
        """
        Generate a diff between two prompt versions.

        Args:
            name: Prompt identifier.
            version_a: First version number.
            version_b: Second version number.

        Returns:
            Unified diff string showing changes.
        """
        if name not in self._prompts:
            raise ValueError(f"Prompt '{name}' not found.")

        record = self._prompts[name]
        ver_a = ver_b = None

        for v in record.versions:
            if v.version == version_a:
                ver_a = v
            if v.version == version_b:
                ver_b = v

        if not ver_a or not ver_b:
            raise ValueError(f"Version {version_a} or {version_b} not found.")

        # Generate unified diff
        diff_lines = difflib.unified_diff(
            ver_a.content.splitlines(keepends=True),
            ver_b.content.splitlines(keepends=True),
            fromfile=f"v{version_a}",
            tofile=f"v{version_b}",
        )
        return "".join(diff_lines)

    def list_prompts(self) -> list[PromptRecord]:
        """Return all prompt records."""
        return list(self._prompts.values())

    def get_record(self, name: str) -> PromptRecord | None:
        """Get the full prompt record with all versions."""
        return self._prompts.get(name)
