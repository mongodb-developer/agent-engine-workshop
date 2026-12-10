"""The LLM behind the trip planner: Claude on Amazon Bedrock."""

from langchain_aws import ChatBedrock
from langchain_core.language_models import BaseChatModel


def build_llm() -> BaseChatModel:
    # Reads AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from the environment
    return ChatBedrock(
        model="global.anthropic.claude-sonnet-4-6",
        region="us-west-2",
        temperature=0,
        max_tokens=4096,
    )
